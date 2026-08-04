"""
Blender 脚本：批量导入 arm/body SMD 动画对并渲染视频。
根据 matched_pairs_preview.json 的内容，逐对导入 arm/body SMD 并渲染。

使用方法：
  blender --background E:\工程文件\blender\odradek.blend --python render_pairs.py
"""

import json
from pathlib import Path

import bpy


# ============================================================
# 配置（可按需修改）
# ============================================================
CONFIG = {
    "json_path": Path(r"E:\DS2EdgeAnimDealer\matched_pairs_preview.json"),
    "smd_dir": Path(r"E:\DS2EdgeAnimDealer\smd_output"),
    "output_dir": Path(r"E:\DS2EdgeAnimDealer\rendered_videos"),
    "armature_arm_name": "arm",
    "armature_body_name": "body",
    "skip_existing": True,  # 跳过已存在的输出文件
}


# ============================================================
# SMD 导入
# ============================================================

def import_smd(filepath: str) -> bool:
    """使用已安装的 SMD 插件导入 SMD 文件。"""
    importers_to_try = [
        ("import_scene.smd", {"filepath": filepath}),
        ("valvesource.import_smd", {"filepath": filepath}),
        ("import_smd.smd", {"filepath": filepath}),
    ]
    for op_path, kwargs in importers_to_try:
        try:
            op = bpy.ops
            for part in op_path.split("."):
                op = getattr(op, part)
            op(**kwargs)
            return True
        except (AttributeError, RuntimeError, TypeError):
            continue
    return False


def select_armature(name: str) -> bool:
    """选中并激活指定名称的骨骼对象。"""
    arm = bpy.data.objects.get(name)
    if not arm or arm.type != "ARMATURE":
        print(f"  [ERROR] 找不到骨骼 '{name}'")
        return False

    # 取消所有选择
    for obj in bpy.data.objects:
        obj.select_set(False)

    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='OBJECT')
    return True


# ============================================================
# 渲染设置
# ============================================================

def setup_render(output_filepath: str, frame_start: int, frame_end: int):
    """配置渲染参数（FFmpeg / MKV / H264）。"""
    scene = bpy.context.scene
    scene.frame_start = frame_start
    scene.frame_end = frame_end

    scene.render.image_settings.file_format = 'FFMPEG'
    scene.render.ffmpeg.format = 'MKV'
    scene.render.ffmpeg.codec = 'H264'
    scene.render.ffmpeg.constant_rate_factor = 'HIGH'
    scene.render.ffmpeg.ffmpeg_preset = 'GOOD'

    scene.render.filepath = output_filepath + ".mkv"
    scene.render.use_file_extension = False
    scene.render.use_overwrite = True


# ============================================================
# 主流程
# ============================================================

def main():
    cfg = CONFIG

    print("=" * 80)
    print("批量导入 SMD 动画对并渲染视频")
    print("=" * 80)

    # ---- 读取配对 JSON ----
    json_path = cfg["json_path"]
    if not json_path.exists():
        print(f"[ERROR] JSON 文件不存在: {json_path}")
        return

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    pairs = data.get("pairs", [])
    if not pairs:
        print("没有找到动画配对，退出")
        return

    print(f"\n共 {len(pairs)} 对动画待处理\n")

    # ---- 确保输出目录存在 ----
    cfg["output_dir"].mkdir(parents=True, exist_ok=True)

    # ---- 逐对处理 ----
    success_count = 0
    skip_count = 0
    fail_count = 0

    for i, pair in enumerate(pairs):
        video_name = pair["video_name"]
        arm_smd_name = pair["arm_smd"]
        body_smd_name = pair["body_smd"]
        frame_count = pair["frame_count"]

        # 输出文件路径（video_name 去掉 .mp4 后缀，渲染器自动加 .mkv）
        output_stem = Path(video_name).stem
        output_path = str(cfg["output_dir"] / output_stem)

        print(f"[{i+1}/{len(pairs)}] {video_name} ({frame_count} 帧)")

        # 检查是否已存在
        if cfg["skip_existing"] and Path(output_path + ".mkv").exists():
            print(f"  已跳过（文件已存在）")
            skip_count += 1
            continue

        # --- 检查 SMD 文件 ---
        arm_smd_path = cfg["smd_dir"] / arm_smd_name
        body_smd_path = cfg["smd_dir"] / body_smd_name

        missing = []
        if not arm_smd_path.exists():
            missing.append(str(arm_smd_path))
        if not body_smd_path.exists():
            missing.append(str(body_smd_path))
        if missing:
            print(f"  [ERROR] SMD 文件不存在: {', '.join(missing)}，跳过")
            fail_count += 1
            continue

        # --- 导入 arm SMD ---
        print(f"  导入 arm: {arm_smd_name}")
        if not select_armature(cfg["armature_arm_name"]):
            fail_count += 1
            continue

        if not import_smd(str(arm_smd_path)):
            print(f"  [ERROR] arm SMD 导入失败，跳过")
            fail_count += 1
            continue

        # --- 导入 body SMD ---
        print(f"  导入 body: {body_smd_name}")
        if not select_armature(cfg["armature_body_name"]):
            fail_count += 1
            continue

        if not import_smd(str(body_smd_path)):
            print(f"  [ERROR] body SMD 导入失败，跳过")
            fail_count += 1
            continue

        # --- 渲染 ---
        frame_start = 0
        frame_end = frame_count - 1
        print(f"  渲染: {output_stem}.mkv (帧 {frame_start}-{frame_end})")

        setup_render(output_path, frame_start, frame_end)
        bpy.context.scene.frame_set(frame_start)

        try:
            bpy.ops.render.render(animation=True)
            print(f"  完成 → {output_path}.mkv")
            success_count += 1
        except Exception as e:
            print(f"  [ERROR] 渲染失败: {e}")
            fail_count += 1

    # ---- 汇总 ----
    print(f"\n{'=' * 80}")
    print(f"处理完毕：成功 {success_count} | 跳过 {skip_count} | 失败 {fail_count}")
    print(f"输出目录: {cfg['output_dir']}")
    print("=" * 80)


if __name__ == "__main__":
    main()
