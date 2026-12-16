from moviepy.editor import VideoFileClip, AudioFileClip, TextClip, CompositeVideoClip, vfx


def create_final_video(
    video_path="render_ql_cutaway.mp4",
    audio_path="voiceover.mp3",
    output_path="final_ql_explainer.mp4",
):
    audio = AudioFileClip(audio_path)
    base_video = VideoFileClip(video_path)

    if base_video.duration < audio.duration:
        loops_needed = int(audio.duration // base_video.duration) + 1
        video = base_video.fx(vfx.loop, n=loops_needed).subclip(0, audio.duration)
    else:
        video = base_video.subclip(0, audio.duration)

    video = video.set_audio(audio)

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
            TextClip(text, fontsize=48, color="white", font="DejaVu-Sans-Bold",
                     stroke_color="black", stroke_width=3, method="caption", size=(900, None))
            .set_position(("center", 1450))
            .set_start(start_t)
            .set_end(actual_end)
        )
        subtitle_clips.append(txt)

    final = CompositeVideoClip([video] + subtitle_clips)
    final.write_videofile(output_path, fps=30, codec="libx264", audio_codec="aac", preset="fast", threads=4)


if __name__ == "__main__":
    create_final_video()
