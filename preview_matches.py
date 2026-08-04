"""
独立预览脚本：在不启动 Blender 的情况下预览 arm/body SMD 匹配结果。

运行方式：
  python preview_matches.py

输出：
  1. 打印所有匹配到的 arm/body 对
  2. 输出匹配统计信息
"""

import re
import json
from pathlib import Path

SMD_DIR = Path(r"E:\DS2EdgeAnimDealer\smd_output")
OUTPUT_JSON = Path(r"E:\DS2EdgeAnimDealer\matched_pairs_preview.json")


def parse_smd_filename(stem: str):
    """解析 SMD 文件名，返回组件字典或 None。

    支持两种格式：
      (可选前缀_)arm|body_(skeleton_id)_(anim_id)(可选后缀)
    例如:
      arm_31126_15712.smd
      body_31126_5070_catcher十字形.smd
      Footsteps_arm_31126_7766.smd
      sd_event_1_arm_31126_17483.smd
    """
    # 统一正则：前缀（可选）、类型、骨架ID、动画ID、后缀（可选）
    m = re.match(r'^(.+_)?(arm|body)_(\d+)_(\d+)(.*)$', stem)
    if m:
        return {
            "prefix": (m.group(1) or "").rstrip("_"),
            "type": m.group(2),
            "skeleton_id": m.group(3),
            "anim_id": m.group(4),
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


def match_arm_body_pairs(smd_dir: Path):
    """扫描 SMD 目录，匹配 arm/body 成对文件。"""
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
        entry = {
            "path": str(fpath),
            "filename": fpath.name,
            "prefix": info["prefix"],
            "skeleton_id": info["skeleton_id"],
            "anim_id": info["anim_id"],
            "frame_count": frame_count,
        }
        if info["type"] == "arm":
            arm_files.append(entry)
        elif info["type"] == "body":
            body_files.append(entry)

    print(f"\n找到 {len(arm_files)} 个 arm 文件, {len(body_files)} 个 body 文件")

    # 按 (prefix, skeleton_id) 分组
    from collections import defaultdict
    arm_by_key = defaultdict(list)
    body_by_key = defaultdict(list)

    for a in arm_files:
        key = (a["prefix"], a["skeleton_id"])
        arm_by_key[key].append(a)
    for b in body_files:
        key = (b["prefix"], b["skeleton_id"])
        body_by_key[key].append(b)

    common_keys = set(arm_by_key.keys()) & set(body_by_key.keys())

    print(f"\n共同的 (前缀, 骨骼ID) 组: {len(common_keys)}")
    print("-" * 80)

    pairs = []
    fallback_pairs = []
    final_unmatched_arm = []
    final_unmatched_body = []

    for key in sorted(common_keys):
        prefix, skel_id = key
        arms = arm_by_key[key]
        bodies = body_by_key[key]

        label = f"{prefix}_{skel_id}" if prefix else f"(空)_{skel_id}"

        # 按帧数分组
        arms_by_frame = defaultdict(list)
        bodies_by_frame = defaultdict(list)
        for a in arms:
            arms_by_frame[a["frame_count"]].append(a)
        for b in bodies:
            bodies_by_frame[b["frame_count"]].append(b)

        common_frames = set(arms_by_frame.keys()) & set(bodies_by_frame.keys())

        # ----- 精确匹配（同帧数） -----
        used_arm_names = set()
        used_body_names = set()
        group_pairs = []

        for fc in sorted(common_frames):
            a_list = arms_by_frame[fc]
            b_list = bodies_by_frame[fc]
            min_count = min(len(a_list), len(b_list))
            for i in range(min_count):
                group_pairs.append({
                    "arm": a_list[i]["filename"],
                    "body": b_list[i]["filename"],
                    "prefix": prefix,
                    "skeleton_id": skel_id,
                    "frame_count": fc,
                    "arm_path": a_list[i]["path"],
                    "body_path": b_list[i]["path"],
                    "fallback": False,
                })
                used_arm_names.add(a_list[i]["filename"])
                used_body_names.add(b_list[i]["filename"])

        # 精确匹配后剩余的文件
        remaining_arms = [a for a in arms if a["filename"] not in used_arm_names]
        remaining_bodies = [b for b in bodies if b["filename"] not in used_body_names]

        # ----- fallback 匹配：arm → 更长的 body -----
        # body 按帧数排序，优先用帧数最小的满足条件者
        bodies_sorted = sorted(remaining_bodies, key=lambda x: x["frame_count"])
        used_body_as_fallback = set()
        used_arm_in_arm_fallback = set()
        for arm in sorted(remaining_arms, key=lambda x: x["frame_count"]):
            matched = False
            for body in bodies_sorted:
                if body["filename"] in used_body_as_fallback:
                    continue
                if body["frame_count"] > arm["frame_count"]:
                    fallback_pairs.append({
                        "arm": arm["filename"],
                        "body": body["filename"],
                        "prefix": prefix,
                        "skeleton_id": skel_id,
                        "frame_count": body["frame_count"],
                        "body_frame_count": body["frame_count"],
                        "arm_path": arm["path"],
                        "body_path": body["path"],
                        "fallback": True,
                        "reason": f"arm {arm['frame_count']}帧 → body {body['frame_count']}帧",
                    })
                    used_body_as_fallback.add(body["filename"])
                    used_arm_in_arm_fallback.add(arm["filename"])
                    matched = True
                    break
        if not matched:
            # 也试试已被其他 arm 用作 fallback 的 body
            for body in bodies_sorted:
                if body["frame_count"] > arm["frame_count"]:
                    fallback_pairs.append({
                        "arm": arm["filename"],
                        "body": body["filename"],
                        "prefix": prefix,
                        "skeleton_id": skel_id,
                        "frame_count": body["frame_count"],
                        "body_frame_count": body["frame_count"],
                        "arm_path": arm["path"],
                        "body_path": body["path"],
                        "fallback": True,
                        "reason": f"arm {arm['frame_count']}帧 → body {body['frame_count']}帧 (重复)",
                    })
                    used_arm_in_arm_fallback.add(arm["filename"])
                    matched = True
                    break
            if not matched:
                final_unmatched_arm.append(arm)

        # ----- fallback 匹配：body → 更长的 arm -----
        arms_sorted = sorted(remaining_arms, key=lambda x: x["frame_count"])
        used_arm_as_fallback = set()
        for body in sorted(remaining_bodies, key=lambda x: x["frame_count"]):
            # 已作为 arm 的 fallback 被使用的 body 跳过
            if body["filename"] in used_body_as_fallback:
                continue
            matched = False
            for arm in arms_sorted:
                if arm["filename"] in used_arm_as_fallback:
                    continue
                if arm["frame_count"] > body["frame_count"]:
                    fallback_pairs.append({
                        "arm": arm["filename"],
                        "body": body["filename"],
                        "prefix": prefix,
                        "skeleton_id": skel_id,
                        "frame_count": arm["frame_count"],
                        "arm_frame_count": arm["frame_count"],
                        "arm_path": arm["path"],
                        "body_path": body["path"],
                        "fallback": True,
                        "reason": f"body {body['frame_count']}帧 → arm {arm['frame_count']}帧",
                    })
                    used_arm_as_fallback.add(arm["filename"])
                    matched = True
                    break
            if not matched:
                # 也试试已被其他 body 用作 fallback 的 arm
                for arm in arms_sorted:
                    if arm["frame_count"] > body["frame_count"]:
                        fallback_pairs.append({
                            "arm": arm["filename"],
                            "body": body["filename"],
                            "prefix": prefix,
                            "skeleton_id": skel_id,
                            "frame_count": arm["frame_count"],
                            "arm_frame_count": arm["frame_count"],
                            "arm_path": arm["path"],
                            "body_path": body["path"],
                            "fallback": True,
                            "reason": f"body {body['frame_count']}帧 → arm {arm['frame_count']}帧 (重复)",
                        })
                        matched = True
                        break
            if not matched:
                final_unmatched_body.append(body)

        # ----- Catch-all: force-match remaining unmatched within this group -----
        remaining_unmatched_arms = [
            a for a in remaining_arms
            if a["filename"] not in used_arm_as_fallback
            and a["filename"] not in used_arm_in_arm_fallback
        ]
        remaining_unmatched_bodies = [
            b for b in remaining_bodies
            if b["filename"] not in used_body_as_fallback
        ]

        for arm in remaining_unmatched_arms:
            # Pick body with frame_count >= arm's, closest to it
            long_enough = [b for b in bodies if b["frame_count"] >= arm["frame_count"]]
            best_body = min(long_enough, key=lambda b: b["frame_count"]) if long_enough else max(bodies, key=lambda b: b["frame_count"])
            max_fc = max(arm["frame_count"], best_body["frame_count"])
            fallback_pairs.append({
                "arm": arm["filename"],
                "body": best_body["filename"],
                "prefix": prefix,
                "skeleton_id": skel_id,
                "frame_count": max_fc,
                "arm_path": arm["path"],
                "body_path": best_body["path"],
                "fallback": True,
                "reason": f"catch-all: arm {arm['frame_count']}帧 → body {best_body['frame_count']}帧",
            })
            # Clean up from final_unmatched_arm
            final_unmatched_arm[:] = [
                x for x in final_unmatched_arm
                if x["filename"] != arm["filename"]
            ]

        for body in remaining_unmatched_bodies:
            # Pick arm with frame_count >= body's, closest to it
            long_enough = [a for a in arms if a["frame_count"] >= body["frame_count"]]
            best_arm = min(long_enough, key=lambda a: a["frame_count"]) if long_enough else max(arms, key=lambda a: a["frame_count"])
            max_fc = max(body["frame_count"], best_arm["frame_count"])
            fallback_pairs.append({
                "arm": best_arm["filename"],
                "body": body["filename"],
                "prefix": prefix,
                "skeleton_id": skel_id,
                "frame_count": max_fc,
                "arm_path": best_arm["path"],
                "body_path": body["path"],
                "fallback": True,
                "reason": f"catch-all: body {body['frame_count']}帧 → arm {best_arm['frame_count']}帧",
            })
            # Clean up from final_unmatched_body
            final_unmatched_body[:] = [
                x for x in final_unmatched_body
                if x["filename"] != body["filename"]
            ]

        pairs.extend(group_pairs)

        arm_fc = sorted(arms_by_frame.keys())
        body_fc = sorted(bodies_by_frame.keys())
        fb_str = f" + {len([p for p in fallback_pairs if p['prefix'] == prefix and p['skeleton_id'] == skel_id])} fallback"
        print(f"[组] {label:45s}  arm帧数={str(arm_fc):20s} body帧数={str(body_fc):20s}  精确匹配={len(group_pairs)}对{fb_str}")

    # ----- Global catch-all: handle orphaned arms/bodies (never in common_keys) -----
    used_arm_filenames = set()
    used_body_filenames = set()
    for p in pairs:
        used_arm_filenames.add(p["arm"])
        used_body_filenames.add(p["body"])
    for p in fallback_pairs:
        used_arm_filenames.add(p["arm"])
        used_body_filenames.add(p["body"])

    orphan_arms = [a for a in arm_files if a["filename"] not in used_arm_filenames]
    orphan_bodies = [b for b in body_files if b["filename"] not in used_body_filenames]

    for arm in orphan_arms:
        # Prefer same skeleton_id, fallback to any body
        candidates = [b for b in body_files
                      if b["filename"] not in used_body_filenames | set(
                          fp.get("body", "") for fp in fallback_pairs
                          if fp.get("arm") == arm["filename"]
                      )]
        if not candidates:
            candidates = [b for b in body_files
                          if b["skeleton_id"] == arm["skeleton_id"]]
        if not candidates:
            candidates = body_files
        best_body = max(candidates, key=lambda b: b["frame_count"])
        # Prefer slightly longer body (closest to arm's frame count, but >=)
        long_enough = [c for c in candidates if c["frame_count"] >= arm["frame_count"]]
        if long_enough:
            best_body = min(long_enough, key=lambda c: c["frame_count"])
        max_fc = max(arm["frame_count"], best_body["frame_count"])
        fallback_pairs.append({
            "arm": arm["filename"],
            "body": best_body["filename"],
            "prefix": arm["prefix"],
            "skeleton_id": arm["skeleton_id"],
            "frame_count": max_fc,
            "arm_path": arm["path"],
            "body_path": best_body["path"],
            "fallback": True,
            "reason": f"global catch-all: arm {arm['frame_count']}帧 → body {best_body['frame_count']}帧",
        })
        used_arm_filenames.add(arm["filename"])

    for body in orphan_bodies:
        candidates = [a for a in arm_files
                      if a["skeleton_id"] == body["skeleton_id"]]
        if not candidates:
            candidates = arm_files
        best_arm = max(candidates, key=lambda a: a["frame_count"])
        # Prefer slightly longer arm (closest to body's frame count, but >=)
        long_enough = [c for c in candidates if c["frame_count"] >= body["frame_count"]]
        if long_enough:
            best_arm = min(long_enough, key=lambda c: c["frame_count"])
        max_fc = max(body["frame_count"], best_arm["frame_count"])
        fallback_pairs.append({
            "arm": best_arm["filename"],
            "body": body["filename"],
            "prefix": body["prefix"],
            "skeleton_id": body["skeleton_id"],
            "frame_count": max_fc,
            "arm_path": best_arm["path"],
            "body_path": body["path"],
            "fallback": True,
            "reason": f"global catch-all: body {body['frame_count']}帧 → arm {best_arm['frame_count']}帧",
        })
        used_body_filenames.add(body["filename"])

    # fallback 对合并到 pairs（fallback 在后）
    pairs.extend(fallback_pairs)

    # 给每对生成视频文件名
    total_exact = len(pairs) - len(fallback_pairs)
    for i, p in enumerate(pairs):
        prefix = p["prefix"]
        skel_id = p["skeleton_id"]
        fc = p["frame_count"]
        group_name = f"{prefix}_{skel_id}" if prefix else f"skel_{skel_id}"
        safe_name = re.sub(r'[<>:"/\\|?*]', "_", group_name)

        if p.get("fallback"):
            fb_num = i + 1 - total_exact
            p["video_name"] = f"anim_{i+1:04d}_{safe_name}_{fc}f_fallback{fb_num:02d}.mp4"
        else:
            p["video_name"] = f"anim_{i+1:04d}_{safe_name}_{fc}f.mp4"

    return pairs, final_unmatched_arm, final_unmatched_body


def main():
    print("=" * 80)
    print("SMD 文件匹配预览")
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
        print(f"  [{i+1:3d}]{fb_tag} {p['prefix']:40s}  skel={p['skeleton_id']:5s}  {p['frame_count']:4d}帧")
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

    # 输出 JSON
    output = {
        "total_pairs": len(pairs),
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
