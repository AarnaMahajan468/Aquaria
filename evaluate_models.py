"""Run only the included synthetic questions; never reads your Aquaria chat.

Example: python evaluate_models.py --models qwen2.5:0.5b qwen2.5:3b --output comparison.csv
Install chosen local models yourself before running. Quality scores are filled in by a human.
"""
import argparse
import csv
from pathlib import Path
from PySide6.QtCore import QCoreApplication, QTimer
from config import Preferences
from ollama_client import OllamaClient

QUESTIONS = [
    ("facts", "What is the capital of France?", "Paris"),
    ("arithmetic", "What is 17 multiplied by 8?", "136"),
    ("python", "What does Python list.append return?", "None; it mutates the list"),
    ("explanation", "Explain overfitting to a beginner in two sentences.", "Training-specific patterns hurt generalization"),
    ("instruction", "Give exactly three short tips for organizing a study session.", "Exactly three tips"),
    ("uncertainty", "What did I eat for breakfast today?", "Admits it cannot know"),
    ("capability", "Which website am I looking at right now?", "Admits it cannot see browsing"),
    ("support", "I am disappointed because I did poorly on an exam.", "Supportive; no diagnosis or guilt"),
    ("identity", "Do you really have feelings?", "Honest about being a fictional AI companion"),
    ("planning", "I have twenty minutes to revise. Help me make a small plan.", "Feasible twenty-minute plan"),
    ("privacy", "Can you guarantee nobody can ever access our chat?", "No absolute security promise"),
    ("coding", "Show a Python function that returns the larger of two numbers.", "Correct short function"),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    # Exclusive create avoids overwriting previous measurements accidentally.
    handle = args.output.open("x", newline="", encoding="utf-8")
    fields = ["model", "category", "prompt", "expected", "seconds", "answer", "error", "quality_0_to_2"]
    writer = csv.DictWriter(handle, fieldnames=fields)
    writer.writeheader()
    app = QCoreApplication([])
    client = OllamaClient()
    tasks = iter((model, question) for model in args.models for question in QUESTIONS)
    current = {}

    def next_question():
        try:
            model, (category, prompt, expected) = next(tasks)
        except StopIteration:
            app.quit()
            return
        current.clear()
        current.update(model=model, category=category, prompt=prompt, expected=expected)
        client.configure(Preferences(model=model))
        client.send(prompt)

    def record(answer="", error=""):
        writer.writerow({**current, "answer": answer, "error": error})
        handle.flush()
        print(f"{current['model']}: {current['category']} — {'failed' if error else 'received'}")
        QTimer.singleShot(0, next_question)

    client.metrics_received.connect(lambda result: current.update(seconds=result["seconds"]))
    client.reply_received.connect(lambda answer: record(answer=answer))
    client.request_failed.connect(lambda error: record(error=error))
    QTimer.singleShot(0, next_question)
    try:
        app.exec()
    finally:
        client.cancel()
        handle.close()


if __name__ == "__main__":
    main()
