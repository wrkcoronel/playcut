from editor.clip import Clip

AUDIO_FORMAT = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"
MAXIMUM_FAST_CLIPS = 16


def build_filters(clips: tuple[Clip, ...]) -> str:
    width, height = _output_size(clips[0])
    frame_rate = clips[0].media.frame_rate
    filters = []
    for index, clip in enumerate(clips):
        filters.append(_video_filter(index, width, height, frame_rate))
        filters.append(_audio_filter(index, clip))
    pairs = "".join(f"[v{index}][a{index}]" for index in range(len(clips)))
    filters.append(f"{pairs}concat=n={len(clips)}:v=1:a=1[video][audio]")
    return ";\n".join(filters)


def build_arguments(
    clips: tuple[Clip, ...], filters_path: str, output_path: str
) -> list[str]:
    arguments = ["-hide_banner", "-loglevel", "error", "-y"]
    for clip in clips:
        if len(clips) > MAXIMUM_FAST_CLIPS:
            arguments += ["-threads", "1"]
        arguments += ["-ss", f"{clip.start:.6f}", "-t", f"{clip.duration:.6f}"]
        arguments += ["-i", clip.media.path]
    arguments += ["-/filter_complex", filters_path]
    arguments += ["-map", "[video]", "-map", "[audio]"]
    arguments += ["-c:v", "libx264", "-preset", "fast", "-crf", "18"]
    arguments += ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"]
    arguments += ["-movflags", "+faststart", "-progress", "pipe:1", "-nostats"]
    arguments += ["-f", "mp4", output_path]
    return arguments


def _output_size(first_clip: Clip) -> tuple[int, int]:
    even_width = first_clip.media.width // 2 * 2
    even_height = first_clip.media.height // 2 * 2
    return even_width, even_height


def _video_filter(index: int, width: int, height: int, frame_rate: float) -> str:
    steps = [
        "setpts=PTS-STARTPTS",
        "scale=iw*sar:ih",
        f"scale={width}:{height}:force_original_aspect_ratio=decrease",
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
        "setsar=1",
        f"fps={frame_rate}",
        "format=yuv420p",
    ]
    return f"[{index}:v:0]{','.join(steps)}[v{index}]"


def _audio_filter(index: int, clip: Clip) -> str:
    duration = f"{clip.duration:.6f}"
    if not clip.media.has_audio:
        silence = "anullsrc=r=48000:cl=stereo"
        return f"{silence},atrim=duration={duration},{AUDIO_FORMAT}[a{index}]"
    volume = 0.0 if clip.muted else clip.volume
    steps = [
        "aresample=48000:async=1:first_pts=0",
        "apad",
        f"atrim=duration={duration}",
        f"volume={volume:.3f}",
    ]
    fade = clip.fade_duration
    if clip.fade_in:
        steps.append(f"afade=t=in:st=0:d={fade:.6f}")
    if clip.fade_out:
        steps.append(f"afade=t=out:st={clip.duration - fade:.6f}:d={fade:.6f}")
    steps.append(AUDIO_FORMAT)
    return f"[{index}:a:0]{','.join(steps)}[a{index}]"
