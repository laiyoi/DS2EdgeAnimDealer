"""Full pipeline: extract binaries, decode, convert to SMD, add headers, label/sound rename.

Chains:
  .json → base64 decode → .edgeskel / .edgeanima
  edgeanimdecompiler64.exe → .txt
  Edgetosmd_i.exe → .smd
  Add nodes header from skeleton JSON Joints
  Export events/sounds via odradek → extract labels + sound resource names
  Rename to: SkelAnimaRes_x_y_{body/arm}_{text}_{sound}.smd
"""
import json
import base64
import subprocess
import re
from pathlib import Path

base_dir = Path(r"e:\DS2EdgeAnimDealer")
skel_json_dir = base_dir / "Skelejson"
anim_json_dir = base_dir / "SkeleAnimaRes"
utiles_dir = base_dir / "utiles"
events_dir = base_dir / "events_out"

skel_out_dir = base_dir / "edgeskel_output"
anim_out_dir = base_dir / "edgeanima_output"
txt_out_dir = base_dir / "txt_output"
smd_out_dir = base_dir / "smd_output"

for d in [skel_out_dir, anim_out_dir, txt_out_dir, smd_out_dir, events_dir]:
    d.mkdir(parents=True, exist_ok=True)

decompiler_exe = utiles_dir / "edgeanimdecompiler64.exe"
tosmd_exe = utiles_dir / "Edgetosmd_i.exe"

odradek = Path(r"D:\下载\odradek\odradek.exe")
odradeksharp = base_dir / "OdradekSharp" / "bin" / "Release" / "net10.0" / "odradeksharp.exe"
odradek_map_json = base_dir / "odradek_anim_map.json"
odradek_map_md = base_dir / "odradek_anim_map.md"
game_src = r"K:\SteamLibrary\steamapps\common\DEATH STRANDING 2 - ON THE BEACH"

BATCH_SIZE = 50

# Skeleton type mapping
SKELETON_TYPES = {"31371": "body", "54425": "arm"}

# ============================================================
# Step 1: Extract EdgeAnimSkeleton → .edgeskel
# ============================================================
print("=" * 60)
print("Step 1: Extracting EdgeAnimSkeleton → .edgeskel")
print("=" * 60)
for skel_file in sorted(skel_json_dir.glob("*.json")):
    data = json.loads(skel_file.read_text(encoding="utf-8"))
    skel_b64 = data.get("EdgeAnimSkeleton", "")
    if not skel_b64:
        print(f"  WARNING: No EdgeAnimSkeleton in {skel_file.name}")
        continue
    skel_bytes = base64.b64decode(skel_b64)
    out_path = skel_out_dir / f"{skel_file.stem}.edgeskel"
    out_path.write_bytes(skel_bytes)
    print(f"  Saved: {out_path.name} ({len(skel_bytes)} bytes)")

# ============================================================
# Step 2: Extract AnimationData → .edgeanima
# ============================================================
print("=" * 60)
print("Step 2: Extracting AnimationData → .edgeanima")
print("=" * 60)
anim_files = sorted(anim_json_dir.glob("*.json"))
for anim_file in anim_files:
    data = json.loads(anim_file.read_text(encoding="utf-8"))
    anim_b64 = data.get("AnimationData", "")
    if not anim_b64:
        print(f"  WARNING: No AnimationData in {anim_file.name}")
        continue
    anim_bytes = base64.b64decode(anim_b64)
    out_path = anim_out_dir / f"{anim_file.stem}.edgeanima"
    out_path.write_bytes(anim_bytes)
    print(f"  Saved: {out_path.name} ({len(anim_bytes)} bytes)")

# ============================================================
# Step 3, 4, 5: .edgeanima → .txt → .smd + Fix headers
# ============================================================
print("=" * 60)
print("Step 3 & 4: Decoding .edgeanima → .txt, then Edgetosmd_i.exe → .smd")
print("=" * 60)

# Collect: anim_stem → (skeleton_group_id, skeleton_index, body/arm)
anim_skeleton_info: dict[str, tuple] = {}

for anim_file in anim_files:
    data = json.loads(anim_file.read_text(encoding="utf-8"))
    anim_b64 = data.get("AnimationData", "")
    if not anim_b64:
        continue

    base_name = anim_file.stem
    anim_anima = anim_out_dir / f"{base_name}.edgeanima"

    # Parse skeleton reference
    skel_ref = data.get("Skeleton", "")
    m = re.search(r'<ref to (\d+):(\d+)>', skel_ref)
    if not m:
        print(f"  WARNING: Cannot parse skeleton ref in {base_name}: '{skel_ref}'")
        continue

    skel_gid = m.group(1)
    skel_idx = m.group(2)
    skel_filename = f"Skeleton_{skel_gid}_{skel_idx}.json"
    skel_json_path = skel_json_dir / skel_filename
    if not skel_json_path.exists():
        print(f"  WARNING: Skeleton file not found: {skel_filename}")
        continue

    # Determine body/arm type
    skel_type = SKELETON_TYPES.get(skel_gid, "")
    anim_skeleton_info[base_name] = (skel_gid, skel_idx, skel_type)

    # Ensure .edgeskel exists
    skel_edgeskel = skel_out_dir / f"{skel_json_path.stem}.edgeskel"
    if not skel_edgeskel.exists():
        skel_data = json.loads(skel_json_path.read_text(encoding="utf-8"))
        skel_b64 = skel_data.get("EdgeAnimSkeleton", "")
        if not skel_b64:
            print(f"  ERROR: No EdgeAnimSkeleton in {skel_filename}")
            continue
        skel_edgeskel.write_bytes(base64.b64decode(skel_b64))
        print(f"  Created: {skel_edgeskel.name}")

    # Step 3: edgeanimdecompiler64.exe -skel <edgeskel> -anim <edgeanima>
    txt_out_path = txt_out_dir / f"{base_name}.txt"
    if not txt_out_path.exists():
        print(f"  Running: edgeanimdecompiler64.exe -skel {skel_edgeskel.name} -anim {anim_anima.name}")
        try:
            with txt_out_path.open("w", encoding="utf-8") as out_f:
                subprocess.run(
                    [str(decompiler_exe), "-skel", str(skel_edgeskel), "-anim", str(anim_anima), "-txt"],
                    stdout=out_f, stderr=subprocess.PIPE, check=True, timeout=120
                )
            print(f"  Decoded: {txt_out_path.name} ({txt_out_path.stat().st_size} bytes)")
        except subprocess.TimeoutExpired:
            print(f"  ERROR: Timeout decoding {base_name}")
            continue
        except subprocess.CalledProcessError as e:
            err = e.stderr.decode("utf-8", errors="replace") if e.stderr else ""
            print(f"  ERROR: Failed to decode {base_name}: {err.strip()}")
            continue
    else:
        pass  # txt already exists, skip

    # Step 4: Edgetosmd_i.exe — txt → SMD (outputs to CWD, same dir as txt)
    # Skip if an already-renamed SMD for the same group_objId exists in smd_out_dir
    m_xy = re.match(r'SkeletonAnimationResource_(\d+_\d+)', base_name)
    xy_key = m_xy.group(1) if m_xy else ""
    existing_for_xy = (
        any(re.search(rf'(?:^|_){re.escape(xy_key)}(?:_|\.)', f.name) for f in smd_out_dir.glob("*.smd"))
        if xy_key else False
    )
    smd_orig_path = smd_out_dir / f"{base_name}.smd"
    if not smd_orig_path.exists() and not existing_for_xy:
        print(f"  Running: Edgetosmd_i.exe {txt_out_path.name}")
        try:
            subprocess.run(
                [str(tosmd_exe), str(txt_out_path)],
                cwd=str(txt_out_dir),  # exe outputs .smd to CWD
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                check=True, timeout=120
            )
            # Edgetosmd_i.exe outputs .smd to CWD (=txt_out_dir)
            tmp_smd = txt_out_path.with_suffix(".smd")
            if tmp_smd.exists():
                tmp_smd.replace(smd_orig_path)
                print(f"  Converted: {smd_orig_path.name} ({smd_orig_path.stat().st_size} bytes)")
            else:
                print(f"  ERROR: Edgetosmd_i.exe didn't produce {tmp_smd.name}")
                continue
        except subprocess.TimeoutExpired:
            print(f"  ERROR: Timeout converting {base_name}")
            continue
        except subprocess.CalledProcessError as e:
            err = e.stderr.decode("utf-8", errors="replace") if e.stderr else ""
            print(f"  ERROR: Edgetosmd_i.exe failed on {base_name}: {err.strip()}")
            continue

# ============================================================
# Step 6: Fix SMD headers - add nodes section with real joint names
# ============================================================
print("=" * 60)
print("Step 6: Fixing SMD headers - adding nodes section with real joint names")
print("=" * 60)


def load_joint_names(skel_json_path: Path):
    data = json.loads(skel_json_path.read_text(encoding="utf-8"))
    names = []
    for j in data.get("Joints", []):
        names.append(j.get("Name", f"joint_{len(names)}"))
    return names


def parse_joint_hierarchy(txt_content: str):
    pattern = re.compile(
        r'Joint\[(\d+)\]\s*\n\s+Name:\s+(0x[0-9a-fA-F]+)\s*\n\s+Parent:\s+(-?\d+)',
        re.MULTILINE
    )
    joints = []
    for m in pattern.finditer(txt_content):
        joints.append((int(m.group(1)), m.group(2), int(m.group(3))))
    return sorted(joints, key=lambda x: x[0])


def make_smd_header(joints):
    lines = ["version 1", "nodes"]
    for idx, name, parent in joints:
        lines.append(f'{idx} "{name}" {parent}')
    lines.append("end")
    lines.append("skeleton")
    return "\n".join(lines) + "\n"


fixed = 0
for txt_file in sorted(txt_out_dir.glob("*.txt")):
    base_name = txt_file.stem
    smd_file = smd_out_dir / f"{base_name}.smd"
    if not smd_file.exists():
        continue

    txt_content = txt_file.read_text(encoding="utf-8")
    joints = parse_joint_hierarchy(txt_content)
    if not joints:
        print(f"  WARNING: No joints found in {txt_file.name}")
        continue

    # Determine skeleton from txt content
    skel_path_match = re.search(r'EdgeAnimSkel:\s+(.+)', txt_content)
    if skel_path_match:
        edgeskel_path = Path(skel_path_match.group(1).strip())
        skel_name = edgeskel_path.stem
        skel_json_path = skel_json_dir / f"{skel_name}.json"
        if skel_json_path.exists():
            real_names = load_joint_names(skel_json_path)
            if len(real_names) == len(joints):
                joints = [(idx, real_names[idx], parent) for idx, _, parent in joints]
            else:
                print(f"  WARNING: Joint count mismatch for {skel_name}: "
                      f"JSON {len(real_names)} vs TXT {len(joints)}")

    header = make_smd_header(joints)
    smd_content = smd_file.read_text(encoding="utf-8")

    # Detect & strip existing header (from txt_to_smd.py), then replace with real names
    skel_marker = "\nskeleton\n"
    skel_pos = smd_content.find(skel_marker)
    if skel_pos >= 0:
        # Has existing header — replace it
        rest = smd_content[skel_pos + len(skel_marker):]
    else:
        # No header (original Edgetosmd.exe output) — prepend
        rest = smd_content

    smd_file.write_text(header + rest, encoding="utf-8")
    print(f"  Fixed: {base_name}.smd ({len(joints)} joints)")
    fixed += 1

print(f"\nSMD headers fixed: {fixed}")

# ============================================================
# Step 7: Export events via odradek, extract text/sound labels
# ============================================================
print("=" * 60)
print("Step 7: Exporting events and extracting text/sound labels")
print("=" * 60)

# Build events → anims mapping
events_to_anim: dict[str, list[str]] = {}
for anim_file in anim_files:
    data = json.loads(anim_file.read_text(encoding="utf-8"))
    events_ref = data.get("Events", "")
    if not events_ref:
        continue
    m = re.search(r'<ref to (\d+):(\d+)>', events_ref)
    if not m:
        continue
    events_to_anim.setdefault(f"{m.group(1)}:{m.group(2)}", []).append(anim_file.stem)

print(f"  {len(events_to_anim)} unique Events references")

# Export events resources if not already present
existing_events = set()
for f in events_dir.glob("SkeletonAnimationEventsResource_*.json"):
    m = re.match(r'SkeletonAnimationEventsResource_(\d+)_(\d+)', f.stem)
    if m:
        existing_events.add(f"{m.group(1)}:{m.group(2)}")

all_events_refs = sorted(events_to_anim.keys())
new_events = [r for r in all_events_refs if r not in existing_events]
if new_events:
    print(f"  Exporting {len(new_events)} SkeletonAnimationEventsResource objects...")
    for i in range(0, len(new_events), BATCH_SIZE):
        batch = new_events[i:i+BATCH_SIZE]
        cmd = [str(odradek), "export", "-f", "json", "-s", game_src, "-o", str(events_dir)] + batch
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)

# Parse events resources, collect texts and sounds
anim_info: dict[str, dict] = {}
sound_ref_to_anim: dict[str, list[str]] = {}

for ev_file in sorted(events_dir.glob("SkeletonAnimationEventsResource_*.json")):
    m = re.match(r'SkeletonAnimationEventsResource_(\d+)_(\d+)', ev_file.stem)
    if not m:
        continue
    ref_key = f"{m.group(1)}:{m.group(2)}"
    anim_names = events_to_anim.get(ref_key, [])

    data = json.loads(ev_file.read_text(encoding="utf-8"))
    for event in data.get("Events", []):
        payload = event.get("Payload", "")
        pm = re.search(r'<ref to (\d+):(\d+)>', payload)
        if not pm:
            continue
        pg, pi = pm.group(1), pm.group(2)
        payload_ref = f"{pg}:{pi}"

        # Check if text or sound
        txt_path = events_dir / f"SkeletonAnimationEventText_{pg}_{pi}.json"
        snd_path = events_dir / f"SkeletonAnimationEventSound_{pg}_{pi}.json"

        if txt_path.exists():
            txt_data = json.loads(txt_path.read_text(encoding="utf-8"))
            label = txt_data.get("Label", "")
            if label:
                for an in anim_names:
                    anim_info.setdefault(an, {"texts": set(), "sounds": set()})
                    anim_info[an]["texts"].add(label)

        elif snd_path.exists():
            snd_data = json.loads(snd_path.read_text(encoding="utf-8"))
            sound_ref = snd_data.get("Sound", "")
            sm = re.search(r'<ref to (\d+):(\d+)>', sound_ref)
            if sm:
                sound_ref_to_anim.setdefault(f"{sm.group(1)}:{sm.group(2)}", []).extend(anim_names)

# Deduplicate
for k in sound_ref_to_anim:
    sound_ref_to_anim[k] = list(set(sound_ref_to_anim[k]))

print(f"  Text labels: {sum(1 for v in anim_info.values() if v['texts'])} anims")
print(f"  Sound refs: {len(sound_ref_to_anim)} unique")

# Export GraphSoundResource
existing_gs = set()
for f in events_dir.glob("GraphSoundResource_*.json"):
    m = re.match(r'GraphSoundResource_(\d+)_(\d+)', f.stem)
    if m:
        existing_gs.add(f"{m.group(1)}:{m.group(2)}")

new_gs = [r for r in sorted(sound_ref_to_anim.keys()) if r not in existing_gs]
if new_gs:
    print(f"  Exporting {len(new_gs)} GraphSoundResource objects...")
    for i in range(0, len(new_gs), BATCH_SIZE):
        batch = new_gs[i:i+BATCH_SIZE]
        cmd = [str(odradek), "export", "-f", "json", "-s", game_src, "-o", str(events_dir)] + batch
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)

# Extract ResourceName
for sound_ref, anim_names in sound_ref_to_anim.items():
    g, i = sound_ref.split(":")
    gs_file = events_dir / f"GraphSoundResource_{g}_{i}.json"
    if not gs_file.exists():
        continue
    gs_data = json.loads(gs_file.read_text(encoding="utf-8"))
    rname = gs_data.get("ResourceName", "")
    if rname:
        clean_name = re.sub(r'[<>:"/\\|?*]', '_', rname)
        for an in anim_names:
            anim_info.setdefault(an, {"texts": set(), "sounds": set()})
            anim_info[an]["sounds"].add(clean_name)

print(f"  Sound names added to {sum(1 for v in anim_info.values() if v['sounds'])} anims")

# ============================================================
# Step 7.5: Load Odradek state/index mapping from OdradekSharp
# ============================================================
print("=" * 60)
print("Step 7.5: Loading Odradek state/index mapping (OdradekSharp)")
print("=" * 60)

if not odradek_map_json.exists() and odradeksharp.exists() and Path(game_src).exists():
    print("  Generating odradek_anim_map.json via OdradekSharp...")
    try:
        subprocess.run(
            [
                str(odradeksharp), "odradek-map", game_src,
                "--out", str(odradek_map_json),
                "--md", str(odradek_map_md),
            ],
            check=True,
        )
    except subprocess.CalledProcessError as e:
        print(f"  WARNING: OdradekSharp odradek-map failed: {e}")

def _sanitize_token(s: str) -> str:
    return re.sub(r'[<>:"/\\|?*\s]+', '_', s).strip('_')


# obj_key ("31126_12685") -> {"role": "arm"|"body", "index": int, "states": list[str], "remap_from": list[int]}
odradek_meta: dict[str, dict] = {}

if odradek_map_json.exists():
    omap = json.loads(odradek_map_json.read_text(encoding="utf-8"))

    def _build_state_by_idx(states_list: list[dict]) -> dict[int, list[str]]:
        by_idx: dict[int, list[str]] = {}
        for st in states_list:
            sname = st.get("StateName", "")
            if not sname:
                continue
            for idx in st.get("AllIndices", []):
                by_idx.setdefault(int(idx), [])
                if sname not in by_idx[int(idx)]:
                    by_idx[int(idx)].append(sname)
        return by_idx

    arm_states_by_idx = _build_state_by_idx(omap.get("ArmStates", []))
    body_states_by_idx = _build_state_by_idx(omap.get("BodyStates", []))

    # Track ArmRemaps: ToIndex -> [FromIndex, ...]
    arm_remap_from: dict[int, list[int]] = {}
    for r in omap.get("ArmRemaps", []):
        fi = int(r["FromIndex"])
        ti = int(r["ToIndex"])
        arm_remap_from.setdefault(ti, [])
        if fi not in arm_remap_from[ti]:
            arm_remap_from[ti].append(fi)

    arm_list_meta: list[dict] = []
    body_list_meta: list[dict] = []

    def _short_sound_label(sound_name: str) -> str:
        s = _sanitize_token(sound_name)
        s = re.sub(r'^sd_sfx_(?:odr|odradek|bb)_sam_', '', s, flags=re.IGNORECASE)
        return s

    def _sound_stems(sounds: list[str]) -> set[str]:
        stems = set()
        for s in sounds:
            sl = re.sub(r'^sd_sfx_(?:odr|odradek|bb)_sam_', '', s.lower())
            sl = re.sub(r'_(?:st|ed|lp|start|end|ready|single|oneshot|short|a|b|01|02|1st|2nd|3rd)$', '', sl)
            if sl:
                stems.add(sl)
        return stems

    for role, comp_key, states_by_idx, bucket in [
        ("arm", "ArmComponent", arm_states_by_idx, arm_list_meta),
        ("body", "BodyComponent", body_states_by_idx, body_list_meta),
    ]:
        comp = omap.get(comp_key) or {}
        for anim in comp.get("Animations", []):
            idx = anim.get("Index")
            oid = anim.get("Id") or {}
            gid = oid.get("GroupId")
            oi = oid.get("ObjectIndex")
            if idx is None or gid is None or oi is None:
                continue
            obj_key = f"{gid}_{oi}"
            states = list(states_by_idx.get(int(idx), []))
            remap_from = arm_remap_from.get(int(idx), []) if role == "arm" else []

            # Inherit states from base animation if this is a remapped Arm variant
            if not states and remap_from:
                inherited: list[str] = []
                for base_idx in remap_from:
                    for s in states_by_idx.get(base_idx, []):
                        if s not in inherited:
                            inherited.append(s)
                states = inherited

            own_sounds = [ev["SoundName"] for ev in anim.get("Events", []) if ev.get("SoundName")]
            entry = {
                "obj_key": obj_key,
                "role": role,
                "index": int(idx),
                "approx_frames": int(anim.get("ApproxFrames", 0)),
                "states": states,
                "remap_from": remap_from,
                "own_sounds": own_sounds,
                "sound_stems": _sound_stems(own_sounds),
                "partner_hint": "",
            }
            odradek_meta[obj_key] = entry
            bucket.append(entry)

            # Merge OdradekSharp-resolved event texts/sounds into anim_info (keeps existing event names too)
            stem = f"SkeletonAnimationResource_{obj_key}"
            for ev in anim.get("Events", []):
                ev_text = ev.get("Text")
                ev_sound = ev.get("SoundName")
                if ev_text:
                    anim_info.setdefault(stem, {"texts": set(), "sounds": set()})
                    anim_info[stem]["texts"].add(re.sub(r'[<>:"/\\|?*]', '_', ev_text))
                if ev_sound:
                    anim_info.setdefault(stem, {"texts": set(), "sounds": set()})
                    anim_info[stem]["sounds"].add(re.sub(r'[<>:"/\\|?*]', '_', ev_sound))

    # Align Arm[0..92] <-> Body[0..63] via weighted LCS on ApproxFrames + States + SoundStems
    # so paired animations can share state/sound hints when one side has no Event of its own.
    base_arms = [a for a in sorted(arm_list_meta, key=lambda x: x["index"]) if not a["remap_from"]]
    all_bodies = sorted(body_list_meta, key=lambda x: x["index"])
    n_a, n_b = len(base_arms), len(all_bodies)
    dp = [[0] * (n_b + 1) for _ in range(n_a + 1)]
    ch = [[0] * (n_b + 1) for _ in range(n_a + 1)]
    for i in range(1, n_a + 1):
        a = base_arms[i - 1]
        for j in range(1, n_b + 1):
            b = all_bodies[j - 1]
            best, act = dp[i - 1][j], 2
            if dp[i][j - 1] > best:
                best, act = dp[i][j - 1], 3
            if a["approx_frames"] > 0 and a["approx_frames"] == b["approx_frames"]:
                sc = 10 + (100 if set(a["states"]) & set(b["states"]) else 0) + (30 if a["sound_stems"] & b["sound_stems"] else 0)
                if dp[i - 1][j - 1] + sc > best:
                    best, act = dp[i - 1][j - 1] + sc, 1
            dp[i][j], ch[i][j] = best, act

    arm_by_idx = {a["index"]: a for a in arm_list_meta}
    arm_idx_partner_body: dict[int, dict] = {}
    i, j = n_a, n_b
    while i > 0 and j > 0:
        if ch[i][j] == 1:
            a, b = base_arms[i - 1], all_bodies[j - 1]
            arm_idx_partner_body[a["index"]] = b
            # Propagate states if one side is missing states
            if not a["states"] and b["states"]:
                a["states"] = list(b["states"])
            elif not b["states"] and a["states"]:
                b["states"] = list(a["states"])
            # Propagate concise partner sound hint if one side has no own sound
            if not a["own_sounds"] and b["own_sounds"]:
                a["partner_hint"] = f"pair_{_short_sound_label(b['own_sounds'][0])}"
            elif not b["own_sounds"] and a["own_sounds"]:
                b["partner_hint"] = f"pair_{_short_sound_label(a['own_sounds'][0])}"
            i -= 1
            j -= 1
        elif ch[i][j] == 2:
            i -= 1
        else:
            j -= 1

    # Also propagate partner sound/state hint to ArmRemaps variants from their base Arm's partner
    for a in arm_list_meta:
        if not a["remap_from"]:
            continue
        for base_idx in a["remap_from"]:
            base_a = arm_by_idx.get(base_idx)
            pb = arm_idx_partner_body.get(base_idx)
            if not a["states"]:
                if base_a and base_a["states"]:
                    a["states"] = list(base_a["states"])
                elif pb and pb["states"]:
                    a["states"] = list(pb["states"])
            if not a["own_sounds"] and not a["partner_hint"]:
                if base_a and base_a["own_sounds"]:
                    a["partner_hint"] = f"pair_{_short_sound_label(base_a['own_sounds'][0])}"
                elif pb and pb["own_sounds"]:
                    a["partner_hint"] = f"pair_{_short_sound_label(pb['own_sounds'][0])}"
            if a["states"] or a["partner_hint"]:
                break

    print(f"  Loaded Odradek metadata for {len(odradek_meta)} animations "
          f"({sum(1 for v in odradek_meta.values() if v['states'])} with DS2.exe states, "
          f"{sum(1 for v in odradek_meta.values() if v['partner_hint'])} with partner hints)")
else:
    print(f"  NOTE: {odradek_map_json.name} not found; skipping Odradek state/index labels")

# ============================================================
# Step 8: Rename SMD files - {state}_{idx}_{text}_{sound}_{body/arm}_x_y{suffix}.smd
# ============================================================
print("=" * 60)
print("Step 8: Renaming SMD files to named format")
print("=" * 60)


def _build_new_name(stem: str, manual_suffix: str = "") -> str:
    """Build new filename from Odradek state/index, event text/sound labels, skeleton type, and IDs."""
    m = re.match(r'SkeletonAnimationResource_(\d+)_(\d+)', stem)
    if not m:
        return f"{stem}{manual_suffix}.smd"
    x, y = m.group(1), m.group(2)
    obj_key = f"{x}_{y}"

    meta = odradek_meta.get(obj_key)
    skel_type = anim_skeleton_info.get(stem, ("", "", ""))[2] if stem in anim_skeleton_info else ""
    if not skel_type and meta:
        skel_type = meta["role"]

    info = anim_info.get(stem, {"texts": set(), "sounds": set()})
    text_part = "_".join(sorted(_sanitize_token(t) for t in info["texts"] if t))
    sound_part = "_".join(sorted(_sanitize_token(s) for s in info["sounds"] if s))

    parts = []
    if meta:
        states = meta["states"]
        if states:
            # Keep tag concise when shared across many states (e.g. wakeup/sleep)
            state_tag = "+".join(states[:3]) + (f"+{len(states)-3}" if len(states) > 3 else "")
            parts.append(state_tag)
        if meta["remap_from"]:
            base_str = "+".join(f"{b:02d}" for b in meta["remap_from"][:2])
            parts.append(f"remap{base_str}")
        parts.append(f"idx{meta['index']:02d}")
        if not sound_part and meta.get("partner_hint"):
            parts.append(meta["partner_hint"])

    if text_part:
        parts.append(text_part)
    if sound_part:
        parts.append(sound_part)
    if skel_type:
        parts.append(skel_type)
    parts += [x, y]

    base_name = "_".join(parts)
    # Guard against Windows path length limits if many sound events exist
    if len(base_name) + len(manual_suffix) > 190 and sound_part:
        short_sound = sorted(_sanitize_token(s) for s in info["sounds"] if s)[0]
        parts_short = [p for p in parts if p != sound_part]
        insert_at = len(parts_short) - (3 if skel_type else 2)
        parts_short.insert(insert_at, short_sound)
        base_name = "_".join(parts_short)

    return f"{base_name}{manual_suffix}.smd"


# Rename SMD files (preserving any trailing manual suffix after {arm|body}_{x}_{y})
smd_renamed = 0
smd_nochange = 0
for smd_file in sorted(smd_out_dir.glob("*.smd")):
    stem = smd_file.stem
    manual_suffix = ""
    m_named = re.match(r'^(?:.+_)?(?:arm|body)_(\d+_\d+)(.*)$', stem)
    m_raw = re.match(r'^SkeletonAnimationResource_(\d+_\d+)(.*)$', stem)
    if m_named:
        orig_stem = f"SkeletonAnimationResource_{m_named.group(1)}"
        manual_suffix = m_named.group(2)
    elif m_raw:
        orig_stem = f"SkeletonAnimationResource_{m_raw.group(1)}"
        manual_suffix = m_raw.group(2)
    else:
        m_tail = re.match(r'.*_(\d+_\d+)$', stem)
        orig_stem = f"SkeletonAnimationResource_{m_tail.group(1)}" if m_tail else stem

    new_name = _build_new_name(orig_stem, manual_suffix)
    new_path = smd_out_dir / new_name

    if smd_file.name != new_name:
        new_path.unlink(missing_ok=True)
        smd_file.replace(new_path)
        print(f"  {smd_file.name} → {new_name}")
        smd_renamed += 1
    else:
        smd_nochange += 1

print(f"  Renamed: {smd_renamed}, Already correct: {smd_nochange}")

print("=" * 60)
print("All done!")
