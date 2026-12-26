from editor.audio_item import AudioItem
from editor.caption import Caption
from editor.clip import Clip
from editor.output_format import OutputFormat, output_format

AUDIO_FORMAT = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"
MAXIMUM_FAST_CLIPS = 16
HD_HEIGHT = 720


def build_filters(
    clips: tuple[Clip, ...],
    captions: tuple[Caption, ...] = (),
    audios: tuple[AudioItem, ...] = (),
) -> str:
    output = output_format(clips)
    filters = []
    for index, clip in enumerate(clips):
        if clip.media.is_image:
            filters.append(_image_filter(index, clip, output))
        else:
            filters.append(_video_filter(index, output))
        filters.append(_audio_filter(index, clip))
    main_audio = "main" if audios else "audio"
    pairs = "".join(f"[v{index}][a{index}]" for index in range(len(clips)))
    filters.append(f"{pairs}concat=n={len(clips)}:v=1:a=1[joined0][{main_audio}]")
    for number, caption in enumerate(captions):
        source = len(clips) + number
        filters.append(_caption_filter(source, number, caption, output))
    filters.append(f"[joined{len(captions)}]format=yuv420p[video]")
    if audios:
        filters += _mix_filters(audios, len(clips) + len(captions))
    return ";\n".join(filters)


def build_arguments(
    clips: tuple[Clip, ...],
    filters_path: str,
    output_path: str,
    image_paths: dict[str, str],
    caption_paths: list[str],
    audios: tuple[AudioItem, ...] = (),
) -> list[str]:
    arguments = ["-hide_banner", "-loglevel", "error", "-y"]
    frame_rate = output_format(clips).frame_rate
    for clip in clips:
        if clip.media.is_image:
            arguments += ["-framerate", f"{frame_rate}"]
            arguments += ["-i", image_paths[clip.media.path]]
            continue
        if len(clips) > MAXIMUM_FAST_CLIPS:
            arguments += ["-threads", "1"]
        arguments += ["-ss", f"{clip.start:.6f}", "-t", f"{clip.duration:.6f}"]
        arguments += ["-i", clip.media.path]
    for path in caption_paths:
        arguments += ["-i", path]
    for item in audios:
        clip = item.clip
        arguments += ["-ss", f"{clip.start:.6f}", "-t", f"{clip.duration:.6f}"]
        arguments += ["-i", clip.media.path]
    arguments += ["-/filter_complex", filters_path]
    arguments += ["-map", "[video]", "-map", "[audio]"]
    arguments += ["-c:v", "libx264", "-preset", "fast", "-crf", "18"]
    arguments += ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"]
    arguments += ["-movflags", "+faststart", "-progress", "pipe:1", "-nostats"]
    arguments += ["-f", "mp4", output_path]
    return arguments


def _image_filter(index: int, clip: Clip, output: OutputFormat) -> str:
    steps = [
        f"scale=out_color_matrix={_color_matrix(output)}:out_range=tv",
        "format=yuv420p",
        "setsar=1",
        "loop=loop=-1:size=1",
        f"fps={output.frame_rate}",
        f"trim=duration={clip.duration:.6f}",
    ]
    return f"[{index}:v:0]{','.join(steps)}[v{index}]"


def _caption_filter(
    source: int, number: int, caption: Caption, output: OutputFormat
) -> str:
    colors = f"scale=out_color_matrix={_color_matrix(output)}:out_range=tv"
    time_range = f"gte(t,{caption.start:.6f})*lt(t,{caption.end:.6f})"
    return (
        f"[{source}:v:0]{colors},format=yuva420p[caption{number}];\n"
        f"[joined{number}][caption{number}]"
        f"overlay=enable='{time_range}'[joined{number + 1}]"
    )


def _mix_filters(audios: tuple[AudioItem, ...], first_source: int) -> list[str]:
    filters = []
    labels = "[main]"
    for source, item in enumerate(audios, start=first_source):
        delay = f"adelay={item.start * 1000:.3f}:all=1"
        filters.append(_audio_filter(source, item.clip))
        filters.append(f"[a{source}]{delay}[placed{source}]")
        labels += f"[placed{source}]"
    mix = f"amix=inputs={len(audios) + 1}:duration=first:normalize=0"
    # Vários sons somados podem passar do máximo; o limitador evita o estalo.
    limiter = "alimiter=limit=0.97:level=0:latency=1"
    filters.append(f"{labels}{mix},{limiter},{AUDIO_FORMAT}[audio]")
    return filters


def _color_matrix(output: OutputFormat) -> str:
    return "bt709" if output.height >= HD_HEIGHT else "smpte170m"


def _video_filter(index: int, output: OutputFormat) -> str:
    width, height = output.width, output.height
    steps = [
        "setpts=PTS-STARTPTS",
        "scale=iw*sar:ih",
        f"scale={width}:{height}:force_original_aspect_ratio=decrease",
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
        "setsar=1",
        f"fps={output.frame_rate}",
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
