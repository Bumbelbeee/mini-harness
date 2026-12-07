from ollama import chat
from ollama import ChatResponse
import os
import subprocess
import sys

# Constants
MODEL = "qwen3.5:9b"
DIRECTORY = r"C:\SecondBrain"
visited = set()

def is_path_allowed(path):
    """
    Helper Function to check if the given path is allowed
    """
    # Add relative paths to the directory
    path = os.path.join(DIRECTORY, path)
    # Resolves ..
    path = os.path.abspath(path) 

    if os.path.commonpath([DIRECTORY, path]) == DIRECTORY:
        return True, path

    return False, f"Invalid Path you are only allowed to work in {DIRECTORY}"

def read_file(path):
    """
    Read a txt file based on a given Path
    Args: path = specifies the path
    """
    # Checks if the Path is allowed
    allowed, path = is_path_allowed(path)
    if not allowed:
        return path
    if path in visited:
        return "The file was already read and is in the context"
    
    
    with open(path, encoding="utf-8", mode="r") as f:
        content = f.read()
        visited.add(path)
        return content
    

def list_directory(path="."):
    """
    returns the data of an given directory
    folders end with /
    Args: path = specifies the directory
        if not specified returns the root
    """
    # Checks if the Path is allowed
    allowed, path = is_path_allowed(path)
    if not allowed:
        return path
    dirlist = os.listdir(path=path)
    newlist = []
    for item in dirlist:
        if os.path.isdir(os.path.join(path, item)):
            newlist.append(item + "/")
        else:
            newlist.append(item)
    return newlist

def search_in_vault(word):
    """
    compares the word with the Theme, Titel, Tags and the whole Text and looks for similarities
    Args: word = word to look for
    """
    path = os.path.join(DIRECTORY, r"_tools\verwandte.py")
    process = subprocess.run([sys.executable, path, word], capture_output=True, text=True)
    if not process.stdout:
        return f"The search gave an Error: {process.stderr}"
    return process.stdout

tools=[read_file, 
       list_directory, 
       search_in_vault,
       ]
available_functions = {
  tool.__name__ : tool for tool in tools
}


def main():

    messages=[]
    # System prompt
    messages.append({
        'role' : 'system',
        'content' : f'You are working in Mikes Second Brain under {DIRECTORY}. You need to answer the user in German. First use the tool search_in_vault to find similar files and then read those files with read_file'
    })
    while True:
        question = input("Du: ")
        if question == "exit":
            break
        
        messages.append({
                    'role' : 'user',
                    'content' : question,
                })
        for _ in range(10):
            
            # Sending the Request to the Model
            response = chat(
                model=MODEL,
                messages=messages,
                tools=tools,
                think=True,
            )

            # Adding the Response of the Model to the Context
            messages.append(response.message)
            print("Thinking: ", response.message.thinking)
            print("Content: ", response.message.content)
            
            

            # Check if there is a tool call
            if response.message.tool_calls:
                # process each tool call
                for call in response.message.tool_calls:
                    # execute tool call
                    if call.function.name in available_functions:
                        print(f"Calling {call.function.name} with arguments {call.function.arguments}")
                        try: 
                            result = available_functions[call.function.name](**call.function.arguments)
                        except Exception as e:
                            result = str(e)
                        print(f"Result: {result}")

                        messages.append({'role': 'tool', 'tool_name': call.function.name, 'content': str(result)})
                    else:
                        messages.append({'role': 'tool', 'tool_name': call.function.name, 'content' : f"The given function {call.function.name} is Unknown available functions: " + ", ".join(available_functions.keys())})
            else:
                break
        else:
            print("Stopped after 10 Steps")
if __name__ == "__main__":
    main()

# LEARNINGS
# Ich muss die alte Nachricht mit an die neue anfrage Hängen damit das Model den Kontext Kennt
# Das Modell bekommt die Tool beschreibungen mitübergeben und entscheidet dann selbst welches es will das schickt es dann in der response und dann muss das programm die toolcalls auswerten udn wieder zum modell schicken
# Ich hänge auch das thinking an dadurch wird der context deutlich schneller voll
# Man muss die Ki immer auch begrenzen das sie nur gewollte sachen macht
# A detailed error is important that the ai can correct it self
