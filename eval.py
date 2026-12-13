from harness import BrainAgent, DIRECTORY
import subprocess
import sys 
import os
import json

QUESTION = "Was steht in meinem Brain zu Evals?"
TARGET_QUERY ="Evals"
QUESTION_COUNT = 5

def find_target(target):
    path = os.path.join(DIRECTORY, r"_tools\verwandte.py")
    process = subprocess.run([sys.executable, path, "--json", "--top", "1",target], capture_output=True, text=True)
    if not process.stdout:
        raise RuntimeError(process.stderr)
    data = json.loads(process.stdout)
    
    if not data:
        raise RuntimeError("The data is empty")
    
    _, path = BrainAgent.is_path_allowed(data[0]['datei'])
    return path

def eval_agent(target):
    responses = []
    for _ in range(QUESTION_COUNT):
        agent = BrainAgent()
        responses.append(agent.new_question(QUESTION, logging=True))

    print("| Lauf | Aufrufe | Ziel gelesen | Done Reason | Eval Count | Antwort sichtbar | Tokens | Answer |")
    print("|------|---------|--------------|-------------|------------|------------------|--------|--------|")
    for number, response in enumerate(responses, start=1):
        readable = "ja" if response['answer_readable'] else "nein"
        done_reason = response['done_reason']
        eval_count = response['eval_count']
        Answer_in_thinking = response['content_into_thinking_fixed']
        target_in = "ja" if target in response['read'] else "nein"
        print(f"| {number} | {response['calls']} | {target_in} | {done_reason} | {eval_count} | {readable} | {response['tokens']} | {Answer_in_thinking} |")

if __name__ == "__main__":
    path = find_target(TARGET_QUERY)
    eval_agent(path)