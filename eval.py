from harness import BrainAgent, DIRECTORY
import subprocess
import sys 
import os
import json
import statistics

QUESTION = "Was steht in meinem Brain zu Evals?"
TARGET_QUERY ="Evals"
QUESTION_COUNT = 10
COLUMNS = ["Lauf", "Aufrufe", "Ziel gelesen", "Antwort sichtbar", "Fakten", "Nachgehakt", "Erfundene Pfade", "Done Reason", "Eval Count", "Tokens"]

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
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "facts.json"), encoding="utf-8") as f:
        facts = json.load(f)
    responses = []
    for _ in range(QUESTION_COUNT):
        agent = BrainAgent(user_available=False)
        responses.append(agent.new_question(QUESTION, logging=True))

    rows = []
    all_missing = []
    for number, response in enumerate(responses, start=1):
        if not response['nudged']:
            nudged = "nein"
        elif response['answer_readable']:
            nudged = "ja, gerettet"
        else:
            nudged = "ja, trotzdem leer"
        missing = check_facts(response['answer'], facts)
        all_missing.extend(missing)
        rows.append([
            number,
            response['calls'],
            "ja" if target in response['read'] else "nein",
            "ja" if response['answer_readable'] else "nein",
            f"{len(facts) - len(missing)}/{len(facts)}",
            nudged,
            response['missing_paths'],
            response['done_reason'],
            response['eval_count'],
            response['tokens'],
        ])
        missing = check_facts(response['answer'], facts)

    # Header and separator are built from the same list, so the column count always matches
    print("| " + " | ".join(COLUMNS) + " |")
    print("|" + "|".join(["---"] * len(COLUMNS)) + "|")
    for row in rows:
        print("| " + " | ".join(str(value) for value in row) + " |")

    # Summary under the table
    n = len(responses)
    calls = [r['calls'] for r in responses]
    tokens = [r['tokens'] for r in responses]
    target_read = sum(target in r['read'] for r in responses)
    readable = sum(r['answer_readable'] for r in responses)
    nudged = sum(r['nudged'] for r in responses)
    rescued = sum(r['nudged'] and r['answer_readable'] for r in responses)
    with_missing = sum(r['missing_paths'] > 0 for r in responses)
    not_stopped = sum(r['done_reason'] != "stop" for r in responses)

    print()
    print(f"**Ergebnis:** Median {statistics.median(calls)} Aufrufe. Ziel gelesen {target_read}/{n}, "
          f"Antwort sichtbar {readable}/{n}, nachgehakt {nudged}/{n} (davon gerettet {rescued}), "
          f"Läufe mit erfundenem Pfad {with_missing}/{n}, nicht mit `stop` beendet {not_stopped}/{n}, "
          f"höchster Tokenstand {max(tokens)}.")
    for fact in facts:
        print(f"- {fact['name']}: fehlt in {all_missing.count(fact['name'])}/{n}")


def normalize(text):
    """
    normalizes the text
    Args: text is the text to be normalized
    """
    text = text.lower()
    text = text.replace("\u00a0", " ")
    text = text.replace(" %", "%")
    return text

def check_facts(answer, facts):
    """
    Checks the text based on facts and returns 
    Args: answer = the text to be checked
    facts = the facts that need to be in facts
    """
    answer = normalize(answer)
    missing = []
    for fact in facts:
        if not (any(wort in answer for wort in fact['groups'][0]) and any(wort in answer for wort in fact['groups'][1])):
            missing.append(fact['name'])

    return missing
            

    

if __name__ == "__main__":
    path = find_target(TARGET_QUERY)
    eval_agent(path)