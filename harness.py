from ollama import chat
from ollama import ChatResponse
import os


def read_file(pfad):
    """
    Read the file based on a given Path
    """
    
    with open(pfad, encoding="utf-8", mode="r") as f:
        content = f.read()

        return content

def list_directory(path="."):
    """
    Returns the ls command
    """
    return os.listdir(".")



MODEL = "qwen3.5:9b"
available_functions = {
  'read_file': read_file,
  'list_directory' : list_directory,
}
tools=[read_file, list_directory]

def main():
    messages=[]
    while True:
        question = input("Du: ")
        messages.append({
                    'role' : 'user',
                    'content' : question,
                })
        if question == "exit":
            break
        while True:
            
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
                        result = available_functions[call.function.name](**call.function.arguments)
                        print(f"Result: {result}")

                        messages.append({'role': 'tool', 'tool_name': call.function.name, 'content': str(result)})
            else:
                break

if __name__ == "__main__":
    main()

# LEARNINGS
# Ich muss die alte Nachricht mit an die neue anfrage Hängen damit das Model den Kontext Kennt
# Das Modell bekommt die Tool beschreibungen mitübergeben und entscheidet dann selbst welches es will das schickt es dann in der response und dann muss das programm die toolcalls auswerten udn wieder zum modell schicken
# Ich hänge auch das thinking an dadurch wird der context deutlich schneller voll