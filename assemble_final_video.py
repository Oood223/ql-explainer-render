import glob

from moviepy import (
    AudioFileClip,
    CompositeVideoClip,
    TextClip,
    VideoFileClip,
    concatenate_videoclips,
    vfx,
)

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def load_base_video():
    parts = sorted(glob.glob("part_*.mp4"))
    if parts:
        clips = [VideoFileClip(path) for path in parts]
        return concatenate_videoclips(clips)
    return VideoFileClip("render_ql_cutaway.mp4")


def create_final_video(
    audio_path="voiceover.mp3",
    output_path="final_ql_explainer.mp4",
):
    audio = AudioFileClip(audio_path)
    base_video = load_base_video()

    if base_video.duration < audio.duration:
        loops_needed = int(audio.duration // base_video.duration) + 1
        video = base_video.with_effects([vfx.Loop(n=loops_needed)]).subclipped(0, audio.duration)
    else:
        video = base_video.subclipped(0, audio.duration)

    video = video.with_audio(audio)
    if video.size[0] != 1080:
        video = video.resized(width=1080)

    captions = [
        (0.0, 3.5, "PAIN IN YOUR LOWER BACK?"),
        (3.5, 6.5, "STOP STRETCHING IT"),
        (6.5, 11.5, "MEET THE QUADRATUS LUMBORUM"),
        (11.5, 18.0, "RUNS FROM PELVIS TO LOWEST RIB"),
        (18.0, 24.0, "HOLDS YOUR SPINE UPRIGHT"),
        (24.0, 31.0, "SITTING & DRIVING FATIGUES IT"),
        (31.0, 38.0, "STRETCHING DOES NOT STRENGTHEN"),
        (38.0, 44.0, "TRAIN IT TO DO ITS JOB"),
        (44.0, 52.0, "STUART McGILL: THE SIDE PLANK"),
        (52.0, 60.0, "HOLD 10 SECONDS // REPEAT"),
        (60.0, video.duration, "TRAIN GLUTES, HIPS & BREATHING"),
    ]

    subtitle_clips = []
    for start_t, end_t, text in captions:
        if start_t >= video.duration:
            break
        actual_end = min(end_t, video.duration)
        txt = (
            TextClip(
                text=text,
                font_size=48,
                color="white",
                font=FONT_PATH,
                stroke_color="black",
                stroke_width=3,
                size=(900, None),
            )
            .with_position(("center", 1450))
            .with_start(start_t)
            .with_end(actual_end)
        )
        subtitle_clips.append(txt)

    final = CompositeVideoClip([video] + subtitle_clips)
    final.write_videofile(output_path, fps=30, codec="libx264", audio_codec="aac", preset="fast", threads=4)


if __name__ == "__main__":
    create_final_video()
