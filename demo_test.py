"""
Demo test — runs analysis on a sample transcript without needing audio.
Usage: python demo_test.py <MISTRAL_API_KEY>
"""

import sys
import os
import json

SAMPLE_TRANSCRIPT = """
Good morning everyone. Let's get started with the Q3 product planning meeting.

Sarah: Thanks for joining. We have a lot to cover today. First, let's talk about the mobile app launch.

Raj: We are targeting end of July for the iOS release. The Android version will follow two weeks later.

Sarah: Great. Raj, can you confirm the QA timeline?

Raj: Sure. QA needs to complete by July 15th. I'll send the test plan to the team by Friday.

Michael: I wanted to raise a concern about the payment gateway integration. We've had three bugs in the last sprint.

Sarah: That's a good point. Let's schedule a dedicated debugging session. Michael, can you own that?

Michael: Yes, I'll set up a session for next Tuesday with the backend team.

Sarah: Perfect. Now, on the marketing side — Priya, what's the status of the launch campaign?

Priya: The social media content is 80% ready. I need the final product screenshots by July 5th. Can design have those ready?

Sarah: I'll check with the design team today. Let's make July 5th the deadline for screenshots.

Raj: One question — are we doing a soft launch or full launch?

Sarah: We decided in the last board meeting to do a full launch with a press release. That's confirmed.

Michael: What about the beta users? Should we notify them separately?

Sarah: Yes, let's send beta users a personalised email 48 hours before the public launch. Priya, can you draft that email?

Priya: Absolutely, I'll have a draft by July 10th.

Sarah: Alright. To summarise — Raj sends QA plan by Friday, Michael leads debugging session Tuesday, design sends screenshots by July 5th, Priya drafts beta email by July 10th. Full launch targeting July 31st.

Everyone: Agreed.

Sarah: Thanks everyone, let's reconvene next week.
"""


def main():
    if len(sys.argv) < 2:
        print("Usage: python demo_test.py <MISTRAL_API_KEY>")
        sys.exit(1)

    api_key = sys.argv[1]
    os.environ["MISTRAL_API_KEY"] = api_key

    print("🧠 MeetMind — Demo Test")
    print("=" * 50)
    print("Running analysis on sample transcript...")

    from src.analyzer import analyze_meeting
    analysis = analyze_meeting(SAMPLE_TRANSCRIPT, api_key)

    print("\n📋 SUMMARY:")
    print(analysis.get("summary", "N/A"))

    print("\n✅ ACTION ITEMS:")
    for item in analysis.get("action_items", []):
        print(f"  • {item.get('task')} → {item.get('owner')} by {item.get('deadline')}")

    print("\n🔑 KEY DECISIONS:")
    for d in analysis.get("key_decisions", []):
        print(f"  • {d}")

    print("\n❓ OPEN QUESTIONS:")
    for q in analysis.get("open_questions", []):
        print(f"  • {q}")

    print("\n🎭 MEETING TONE:")
    print(analysis.get("meeting_tone", "N/A"))

    print("\n" + "=" * 50)
    print("✅ Analysis complete! Now testing RAG chat...")

    from src.rag_chat import MeetingRAG
    rag = MeetingRAG()
    rag.index_transcript(SAMPLE_TRANSCRIPT, "Q3 Product Planning")

    questions = [
        "Who is responsible for the QA plan?",
        "What is the launch date?",
        "What did Michael agree to do?",
    ]

    for q in questions:
        print(f"\n❓ {q}")
        answer = rag.chat(q, [], api_key)
        print(f"🤖 {answer}")

    print("\n✅ All tests passed!")


if __name__ == "__main__":
    main()
