"""
独立预览脚本：在不启动 Blender 的情况下预览 arm/body SMD 匹配结果。

优先使用 OdradekSharp 生成的 odradek_anim_map.json（结合 DS2.exe 状态机下标、
ArmRemaps 变体重映射与 AnimationResources 顺序帧数对齐）进行精确匹配；
剩余未纳入映射表的文件回退到原有的前缀 + 帧数匹配逻辑。

运行方式：
  python preview_matches.py

输出：
  1. 打印所有匹配到的 arm/body 对
  2. 输出 matched_pairs_preview.json（兼容 render_pairs.py 与 concat_videos.py）
"""

import re
import json
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(r"E:\DS2EdgeAnimDealer")
SMD_DIR = BASE_DIR / "smd_output"
ODRADECK_MAP_JSON = BASE_DIR / "odradek_anim_map.json"
OUTPUT_JSON = BASE_DIR / "matched_pairs_preview.json"


def parse_smd_filename(stem: str):
    """解析 SMD 文件名，返回组件字典或 None。

    支持格式：
      (可选前缀_)arm|body_(group_id)_(obj_idx)(可选后缀)
    例如:
      arm_31126_15712.smd
      SearchEnemy_idx07_arm_31126_12685_手电筒lp.smd
      StressMax_idx00_sd_sfx_odr_sam_autointoxication_st_arm_31126_6547.smd
    """
    m = re.match(r'^(.+_)?(arm|body)_(\d+)_(\d+)(.*)$', stem)
    if m:
        return {
            "prefix": (m.group(1) or "").rstrip("_"),
            "type": m.group(2),
            "skeleton_id": m.group(3),  # 实际为 group_id，保持字段名兼容下游脚本
            "anim_id": m.group(4),
            "suffix": m.group(5),
        }
    return None


def parse_smd_frame_count(smd_path: Path) -> int:
    """从 SMD 文件中统计骨骼动画帧数。"""
    count = 0
    try:
        with open(smd_path, "r", encoding="utf-8") as f:
            in_skeleton = False
            for line in f:
                stripped = line.strip()
                if stripped == "skeleton":
                    in_skeleton = True
                    continue
                if stripped == "end" and in_skeleton:
                    break
                if in_skeleton and stripped.startswith("time "):
                    count += 1
    except Exception as e:
        print(f"  [ERROR] 无法读取 {smd_path.name}: {e}")
    return count


def _sound_stems(sounds: list[str]) -> set[str]:
    """提取音效名的核心语义词干，用于辅助对齐评分。"""
    stems = set()
    for s in sounds:
        s_low = s.lower()
        s_low = re.sub(r'^sd_sfx_(?:odr|odradek|bb)_sam_', '', s_low)
        s_low = re.sub(r'_(?:st|ed|lp|start|end|ready|single|oneshot|short|a|b|01|02|1st|2nd|3rd)$', '', s_low)
        if s_low:
            stems.add(s_low)
    return stems


def load_odradek_map(map_path: Path):
    """加载 odradek_anim_map.json，返回按 object_key ('31126_12685') 索引的元数据。"""
    if not map_path.exists():
        return {}, {}, {}

    omap = json.loads(map_path.read_text(encoding="utf-8"))

    def _states_by_idx(states_list):
        by_idx = defaultdict(list)
        for st in states_list:
            sname = st.get("StateName", "")
            if not sname:
                continue
            for idx in st.get("AllIndices", []):
                if sname not in by_idx[int(idx)]:
                    by_idx[int(idx)].append(sname)
        return by_idx

    arm_states_by_idx = _states_by_idx(omap.get("ArmStates", []))
    body_states_by_idx = _states_by_idx(omap.get("BodyStates", []))

    # ArmRemaps: ToIndex -> [FromIndex, ...]
    arm_remap_from = defaultdict(list)
    for r in omap.get("ArmRemaps", []):
        fi, ti = int(r["FromIndex"]), int(r["ToIndex"])
        if fi not in arm_remap_from[ti]:
            arm_remap_from[ti].append(fi)

    arm_meta = {}
    body_meta = {}
    for target_dict, comp_key, states_by_idx, is_arm in [
        (arm_meta, "ArmComponent", arm_states_by_idx, True),
        (body_meta, "BodyComponent", body_states_by_idx, False),
    ]:
        comp = omap.get(comp_key) or {}
        for anim in comp.get("Animations", []):
            idx = anim.get("Index")
            oid = anim.get("Id") or {}
            gid, oi = oid.get("GroupId"), oid.get("ObjectIndex")
            if idx is None or gid is None or oi is None:
                continue
            key = f"{gid}_{oi}"
            states = list(states_by_idx.get(int(idx), []))
            remap_from = list(arm_remap_from.get(int(idx), [])) if is_arm else []
            if not states and remap_from:
                for b_idx in remap_from:
                    for s in states_by_idx.get(b_idx, []):
                        if s not in states:
                            states.append(s)
            sounds = [ev["SoundName"] for ev in anim.get("Events", []) if ev.get("SoundName")]
            target_dict[key] = {
                "index": int(idx),
                "states": states,
                "remap_from": remap_from,
                "sounds": sounds,
                "sound_stems": _sound_stems(sounds),
                "approx_frames": int(anim.get("ApproxFrames", 0)),
            }

    return arm_meta, body_meta, dict(arm_remap_from)


def _align_odradek_lcs(arm_entries: list[dict], body_entries: list[dict]) -> list[tuple[dict, dict, str]]:
    """
    利用 Arm[0..92] 与 Body[0..63] 均按原动画名字母序排列的特性，
    用带权单调序列对齐（DP / LCS）匹配同帧数的 (arm, body) 对：
      - 共享 DS2.exe 状态名：+100
      - 共享音效词干：+30
      - 基础同帧数单调对齐：+10
    """
    n, m = len(arm_entries), len(body_entries)
    if n == 0 or m == 0:
        return []

    dp = [[0] * (m + 1) for _ in range(n + 1)]
    choice = [[0] * (m + 1) for _ in range(n + 1)]  # 1=match, 2=skip arm, 3=skip body

    for i in range(1, n + 1):
        a = arm_entries[i - 1]
        a_states = set(a["states"])
        a_stems = a["sound_stems"]
        for j in range(1, m + 1):
            b = body_entries[j - 1]

            best = dp[i - 1][j]
            act = 2
            if dp[i][j - 1] > best:
                best = dp[i][j - 1]
                act = 3

            if a["frame_count"] == b["frame_count"]:
                shared_states = a_states & set(b["states"])
                shared_stems = a_stems & b["sound_stems"]
                score = 10 + (100 if shared_states else 0) + (30 if shared_stems else 0)
                cand = dp[i - 1][j - 1] + score
                if cand > best:
                    best = cand
                    act = 1

            dp[i][j] = best
            choice[i][j] = act

    aligned = []
    i, j = n, m
    while i > 0 and j > 0:
        act = choice[i][j]
        if act == 1:
            a, b = arm_entries[i - 1], body_entries[j - 1]
            shared = sorted(set(a["states"]) & set(b["states"]))
            if shared:
                src = f"odradek_state({'+'.join(shared)})"
            elif a["sound_stems"] & b["sound_stems"]:
                src = "odradek_order+sound"
            else:
                src = "odradek_order+frame"
            aligned.append((a, b, src))
            i -= 1
            j -= 1
        elif act == 2:
            i -= 1
        else:
            j -= 1

    aligned.reverse()
    return aligned


def match_arm_body_pairs(smd_dir: Path):
    """扫描 SMD 目录，优先按 Odradek 状态机/下标精确匹配，再对剩余文件回退到前缀+帧数匹配。"""
    arm_meta, body_meta, _ = load_odradek_map(ODRADECK_MAP_JSON)
    if arm_meta or body_meta:
        print(f"已加载 {ODRADECK_MAP_JSON.name}: Arm={len(arm_meta)} 条, Body={len(body_meta)} 条")

    arm_files = []
    body_files = []

    for fpath in sorted(smd_dir.glob("*.smd")):
        info = parse_smd_filename(fpath.stem)
        if info is None:
            continue
        frame_count = parse_smd_frame_count(fpath)
        if frame_count == 0:
            print(f"  [WARN] {fpath.name} 帧数为 0，跳过")
            continue
        obj_key = f"{info['skeleton_id']}_{info['anim_id']}"
        meta = (arm_meta if info["type"] == "arm" else body_meta).get(obj_key)
        entry = {
            "path": str(fpath),
            "filename": fpath.name,
            "prefix": info["prefix"],
            "skeleton_id": info["skeleton_id"],
            "anim_id": info["anim_id"],
            "obj_key": obj_key,
            "frame_count": frame_count,
            "odradek_index": meta["index"] if meta else None,
            "states": meta["states"] if meta else [],
            "remap_from": meta["remap_from"] if meta else [],
            "sound_stems": meta["sound_stems"] if meta else set(),
        }
        if info["type"] == "arm":
            arm_files.append(entry)
        elif info["type"] == "body":
            body_files.append(entry)

    print(f"\n找到 {len(arm_files)} 个 arm 文件, {len(body_files)} 个 body 文件")

    pairs = []
    fallback_pairs = []
    used_arm_filenames = set()
    used_body_filenames = set()

    # ============================================================
    # 阶段 1：Odradek 状态机 + 顺序同帧数对齐（LCS）
    # ============================================================
    odr_arms = sorted([a for a in arm_files if a["odradek_index"] is not None], key=lambda x: x["odradek_index"])
    odr_bodies = sorted([b for b in body_files if b["odradek_index"] is not None], key=lambda x: x["odradek_index"])
    arm_idx_to_matched_body: dict[int, dict] = {}

    if odr_arms and odr_bodies:
        # Pass 1A: 主序列单调对齐（排除 ArmRemaps 中的纯变体，留给 Pass 1B 精确绑定到原动作的 Body）
        base_arms = [a for a in odr_arms if not a["remap_from"]]
        aligned = _align_odradek_lcs(base_arms, odr_bodies)
        for a, b, src in aligned:
            shared_states = sorted(set(a["states"]) & set(b["states"]))
            union_states = sorted(set(a["states"]) | set(b["states"]))
            pairs.append({
                "arm": a["filename"],
                "body": b["filename"],
                "prefix": "+".join(shared_states or union_states) or a["prefix"],
                "skeleton_id": a["skeleton_id"],
                "frame_count": a["frame_count"],
                "arm_path": a["path"],
                "body_path": b["path"],
                "arm_index": a["odradek_index"],
                "body_index": b["odradek_index"],
                "states": shared_states or union_states,
                "match_source": src,
                "fallback": False,
                "reason": f"Arm[{a['odradek_index']}] ↔ Body[{b['odradek_index']}] ({src})",
            })
            used_arm_filenames.add(a["filename"])
            used_body_filenames.add(b["filename"])
            arm_idx_to_matched_body[a["odradek_index"]] = b

        # Pass 1B: ArmRemaps 变体直接复用其基础 Arm 对应的 Body
        for a in odr_arms:
            if a["filename"] in used_arm_filenames or not a["remap_from"]:
                continue
            matched_body = None
            base_used = None
            for base_idx in a["remap_from"]:
                cand = arm_idx_to_matched_body.get(base_idx)
                if cand is not None:
                    matched_body = cand
                    base_used = base_idx
                    break
            if matched_body is not None:
                union_states = sorted(set(a["states"]) | set(matched_body["states"]))
                pairs.append({
                    "arm": a["filename"],
                    "body": matched_body["filename"],
                    "prefix": "+".join(union_states) or a["prefix"],
                    "skeleton_id": a["skeleton_id"],
                    "frame_count": max(a["frame_count"], matched_body["frame_count"]),
                    "arm_path": a["path"],
                    "body_path": matched_body["path"],
                    "arm_index": a["odradek_index"],
                    "body_index": matched_body["odradek_index"],
                    "states": union_states,
                    "match_source": "odradek_remap",
                    "fallback": False,
                    "reason": f"Arm[{a['odradek_index']}] (remap of Arm[{base_used}]) ↔ Body[{matched_body['odradek_index']}]",
                })
                used_arm_filenames.add(a["filename"])
                arm_idx_to_matched_body[a["odradek_index"]] = matched_body

        # Pass 1C: 剩余未匹配的 Odradek Arm（如 Pacify 变体 Arm[65..72]）与同状态或同帧数 Odradek Body 配对
        for a in odr_arms:
            if a["filename"] in used_arm_filenames:
                continue
            # 优先同帧数 + 同状态，其次同帧数中下标最接近者
            same_fc_bodies = [b for b in odr_bodies if b["frame_count"] == a["frame_count"]]
            if same_fc_bodies:
                a_states = set(a["states"])
                def _score_body(b):
                    shared = 1 if (a_states & set(b["states"])) else 0
                    unused = 1 if b["filename"] not in used_body_filenames else 0
                    return (shared, unused, -abs(b["odradek_index"] - a["odradek_index"]))
                best_b = max(same_fc_bodies, key=_score_body)
                union_states = sorted(set(a["states"]) | set(best_b["states"]))
                pairs.append({
                    "arm": a["filename"],
                    "body": best_b["filename"],
                    "prefix": "+".join(union_states) or a["prefix"],
                    "skeleton_id": a["skeleton_id"],
                    "frame_count": a["frame_count"],
                    "arm_path": a["path"],
                    "body_path": best_b["path"],
                    "arm_index": a["odradek_index"],
                    "body_index": best_b["odradek_index"],
                    "states": union_states,
                    "match_source": "odradek_variant_frame",
                    "fallback": False,
                    "reason": f"Arm[{a['odradek_index']}] ↔ Body[{best_b['odradek_index']}] (同帧数变体复用)",
                })
                used_arm_filenames.add(a["filename"])
                used_body_filenames.add(best_b["filename"])

        print(f"Odradek 映射精确匹配: {len(pairs)} 对 "
              f"(已匹配 Arm={len(used_arm_filenames)}/{len(arm_files)}, Body={len(used_body_filenames)}/{len(body_files)})")

    # ============================================================
    # 阶段 2：剩余未匹配文件回退到前缀 + 帧数 + 全局兜底匹配
    # ============================================================
    rem_arms = [a for a in arm_files if a["filename"] not in used_arm_filenames]
    rem_bodies = [b for b in body_files if b["filename"] not in used_body_filenames]

    # 先对剩余文件尝试同帧数精确匹配
    rem_bodies_by_fc = defaultdict(list)
    for b in rem_bodies:
        rem_bodies_by_fc[b["frame_count"]].append(b)

    for a in list(rem_arms):
        cands = rem_bodies_by_fc.get(a["frame_count"], [])
        if cands:
            b = cands.pop(0)
            pairs.append({
                "arm": a["filename"],
                "body": b["filename"],
                "prefix": a["prefix"] or b["prefix"],
                "skeleton_id": a["skeleton_id"],
                "frame_count": a["frame_count"],
                "arm_path": a["path"],
                "body_path": b["path"],
                "arm_index": a["odradek_index"],
                "body_index": b["odradek_index"],
                "states": sorted(set(a["states"]) | set(b["states"])),
                "match_source": "frame_exact",
                "fallback": False,
                "reason": f"剩余同帧数匹配 ({a['frame_count']}帧)",
            })
            used_arm_filenames.add(a["filename"])
            used_body_filenames.add(b["filename"])

    # 仍未匹配的 Arm / Body 走全局兜底（复用全量池中最接近且 >= 自身帧数的搭档）
    orphan_arms = [a for a in arm_files if a["filename"] not in used_arm_filenames]
    orphan_bodies = [b for b in body_files if b["filename"] not in used_body_filenames]

    for a in orphan_arms:
        cands = [b for b in body_files if b["skeleton_id"] == a["skeleton_id"]] or body_files
        long_enough = [b for b in cands if b["frame_count"] >= a["frame_count"]]
        best_b = min(long_enough, key=lambda b: b["frame_count"]) if long_enough else max(cands, key=lambda b: b["frame_count"])
        fallback_pairs.append({
            "arm": a["filename"],
            "body": best_b["filename"],
            "prefix": a["prefix"],
            "skeleton_id": a["skeleton_id"],
            "frame_count": max(a["frame_count"], best_b["frame_count"]),
            "arm_path": a["path"],
            "body_path": best_b["path"],
            "arm_index": a["odradek_index"],
            "body_index": best_b["odradek_index"],
            "states": sorted(set(a["states"]) | set(best_b["states"])),
            "match_source": "fallback",
            "fallback": True,
            "reason": f"fallback: arm {a['frame_count']}帧 → body {best_b['frame_count']}帧",
        })
        used_arm_filenames.add(a["filename"])

    for b in orphan_bodies:
        cands = [a for a in arm_files if a["skeleton_id"] == b["skeleton_id"]] or arm_files
        long_enough = [a for a in cands if a["frame_count"] >= b["frame_count"]]
        best_a = min(long_enough, key=lambda a: a["frame_count"]) if long_enough else max(cands, key=lambda a: a["frame_count"])
        fallback_pairs.append({
            "arm": best_a["filename"],
            "body": b["filename"],
            "prefix": b["prefix"],
            "skeleton_id": b["skeleton_id"],
            "frame_count": max(b["frame_count"], best_a["frame_count"]),
            "arm_path": best_a["path"],
            "body_path": b["path"],
            "arm_index": best_a["odradek_index"],
            "body_index": b["odradek_index"],
            "states": sorted(set(best_a["states"]) | set(b["states"])),
            "match_source": "fallback",
            "fallback": True,
            "reason": f"fallback: body {b['frame_count']}帧 → arm {best_a['frame_count']}帧",
        })
        used_body_filenames.add(b["filename"])

    # 按 Odradek Arm 下标排序精确对，fallback 放在后面
    pairs.sort(key=lambda p: (p["arm_index"] is None, p["arm_index"] if p["arm_index"] is not None else 9999, p["arm"]))
    total_exact = len(pairs)
    pairs.extend(fallback_pairs)

    # 生成视频文件名（保持简短且安全，兼容 render_pairs.py / concat_videos.py）
    for i, p in enumerate(pairs):
        fc = p["frame_count"]
        ai = p.get("arm_index")
        bi = p.get("body_index")
        states = p.get("states") or []
        state_part = "+".join(states[:2]) if states else ""

        if ai is not None and bi is not None:
            tag = f"{state_part}_a{ai:02d}_b{bi:02d}" if state_part else f"a{ai:02d}_b{bi:02d}"
        else:
            prefix = p["prefix"]
            skel_id = p["skeleton_id"]
            tag = f"{prefix}_{skel_id}" if prefix else f"skel_{skel_id}"

        safe_tag = re.sub(r'[<>:"/\\|?*\s]+', "_", tag).strip("_")[:60]
        if p.get("fallback"):
            fb_num = i + 1 - total_exact
            p["video_name"] = f"anim_{i+1:04d}_{safe_tag}_{fc}f_fallback{fb_num:02d}.mp4"
        else:
            p["video_name"] = f"anim_{i+1:04d}_{safe_tag}_{fc}f.mp4"

    final_unmatched_arm = [a for a in arm_files if a["filename"] not in used_arm_filenames]
    final_unmatched_body = [b for b in body_files if b["filename"] not in used_body_filenames]
    return pairs, final_unmatched_arm, final_unmatched_body


def main():
    print("=" * 80)
    print("SMD 文件匹配预览（Odradek 状态机 + 帧数对齐）")
    print("=" * 80)
    print(f"扫描目录: {SMD_DIR}")

    if not SMD_DIR.exists():
        print(f"[ERROR] 目录不存在: {SMD_DIR}")
        return

    pairs, unmatched_arm, unmatched_body = match_arm_body_pairs(SMD_DIR)

    print("\n" + "=" * 80)
    exact_count = len([p for p in pairs if not p.get("fallback")])
    fb_count = len([p for p in pairs if p.get("fallback")])
    print(f"\n精确匹配: {exact_count} 对 | Fallback 匹配: {fb_count} 对 | 总计: {len(pairs)} 对")
    print("-" * 80)

    for i, p in enumerate(pairs):
        fb_tag = " [FALLBACK]" if p.get("fallback") else ""
        src_tag = f" [{p.get('match_source', '')}]" if p.get("match_source") else ""
        ai = f"a{p['arm_index']:02d}" if p.get("arm_index") is not None else "a--"
        bi = f"b{p['body_index']:02d}" if p.get("body_index") is not None else "b--"
        print(f"  [{i+1:3d}]{fb_tag}{src_tag} {ai}↔{bi}  {p['frame_count']:4d}帧  states={','.join(p.get('states', [])) or '-'}")
        print(f"         arm  = {p['arm']}")
        print(f"         body = {p['body']}")
        if p.get("reason"):
            print(f"         ({p['reason']})")

    if unmatched_arm:
        print(f"\n未匹配的 arm 文件: {len(unmatched_arm)}")
        for a in unmatched_arm:
            print(f"  - {a['filename']} ({a['frame_count']}帧)")

    if unmatched_body:
        print(f"\n未匹配的 body 文件: {len(unmatched_body)}")
        for b in unmatched_body:
            print(f"  - {b['filename']} ({b['frame_count']}帧)")

    output = {
        "total_pairs": len(pairs),
        "exact_pairs": exact_count,
        "fallback_pairs": fb_count,
        "unmatched_arm_count": len(unmatched_arm),
        "unmatched_body_count": len(unmatched_body),
        "pairs": [
            {
                "video_name": p["video_name"],
                "arm_smd": p["arm"],
                "body_smd": p["body"],
                "prefix": p["prefix"],
                "skeleton_id": p["skeleton_id"],
                "frame_count": p["frame_count"],
                "arm_index": p.get("arm_index"),
                "body_index": p.get("body_index"),
                "states": p.get("states", []),
                "match_source": p.get("match_source", ""),
                "fallback": p.get("fallback", False),
            }
            for p in pairs
        ],
        "unmatched_arm": [{"filename": a["filename"], "frame_count": a["frame_count"]} for a in unmatched_arm],
        "unmatched_body": [{"filename": b["filename"], "frame_count": b["frame_count"]} for b in unmatched_body],
    }

    OUTPUT_JSON.write_text(
        json.dumps(output, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\n预览结果已保存到: {OUTPUT_JSON}")


if __name__ == "__main__":
    main()
