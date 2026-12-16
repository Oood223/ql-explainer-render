import asyncio
import edge_tts

SCRIPT_TEXT = (
    "So you've got pain right here, across your lower back, just above your belt? "
    "Stop stretching your back like this for a second. "
    "There's a muscle right here, and pulling on it isn't the only way to work with it. "
    "It's your quadratus lumborum, and it runs from the top of your pelvis to your lowest rib "
    "and into the sides of your lower spine. "
    "When it works, it helps hold your spine upright, bends you to the side, "
    "and keeps that lowest rib steady when you breathe in. "
    "Now think about your day. You sit at a desk, you drive, you carry your bags on one side, "
    "and this muscle is holding you up the whole time. "
    "So when it aches, it makes sense that you want to fold over and stretch it. "
    "A stretch can feel good for a minute, but it doesn't make a muscle any better at holding you up. "
    "So instead of pulling on it, train it to do its job. "
    "Spine researcher Stuart McGill found that the side plank works this muscle hard "
    "while keeping the load on your spine low. "
    "Lie on your side with your elbow under your shoulder, and keep your knees bent if you're just starting. "
    "Lift your hips until your body makes one straight line, and keep breathing. "
    "Hold for ten seconds, rest, and do a few rounds on each side. "
    "One exercise won't fix everything, because your lower back is rarely the whole story. "
    "Your hips, your glutes, and your breathing all decide how much your back has to hold. "
    "Send this to someone who's always stretching their back."
)

VOICE = "en-US-GuyNeural"
OUTPUT_FILE = "voiceover.mp3"


async def generate_speech():
    communicate = edge_tts.Communicate(SCRIPT_TEXT, VOICE, rate="+3%", pitch="+0Hz")
    await communicate.save(OUTPUT_FILE)
    print(f"Voiceover saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    asyncio.run(generate_speech())
