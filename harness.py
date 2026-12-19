from ollama import chat
from ollama import ChatResponse
from ollama import ResponseError
import os
import subprocess
import sys

# Constants
MODEL = "qwen3.5:9b"
DIRECTORY = r"C:\SecondBrain"
MAX_READ_FILE_COUNT = 3
CONTEXT_SIZE = 8192









class BrainAgent:
    def __init__(self, user_available=True):
        self.messages = []
        self.visited = set()
        self.read_file_count = 0
        self.missing_path_count = 0
        self.user_available = user_available
        # Functions
        self.tools=[
            self.read_file, 
            self.list_directory, 
            self.search_in_vault,
            self.write_note,
        ]
        self.available_functions = {
            tool.__name__ : tool for tool in self.tools
        }

        # System Prompt
        self.messages.append({
            'role' : 'system',
            'content' : f'You are working in Mikes Second Brain under {DIRECTORY}. You need to answer the user in German. First use the tool search_in_vault to find similar files and then read those files with read_file. If the user wants you to write a file you can write it with write_note.'
        })


    def new_question(self, question, logging=False):
        question_result = {'tokens' : 0,
                    'answer' : "",
                    'calls': 0,
                    'read' : [],
                    'answer_readable' : False,
                    'eval_count' : 0,
                    'done_reason' : "",
                    'nudged' : False,
                    'missing_paths' : 0,
                    }   

        self.read_file_count = 0
        self.missing_path_count = 0
        visited_before = set(self.visited)
        self.messages.append({
                    'role' : 'user',
                    'content' : question,
                })
        for _ in range(10):
            
            # Sending the Request to the Model
            try:
                response = chat(
                    model=MODEL,
                    messages=self.messages,
                    tools=self.tools,
                    think=True,
                    options={"num_ctx": CONTEXT_SIZE}

                )
                
            except ResponseError as e:
                if logging:
                    print(f"Response Error: {e}")
                break

            # Adding the Response of the Model to the Context
            self.messages.append({'role' : response.message.role,
                                'content' : response.message.content,
                                'tool_calls' : response.message.tool_calls
                                })

            # Check if the response is only in thinking
            if not response.message.content and not response.message.tool_calls:
                question_result['nudged'] = True
                self.messages.append({
                    'role' : 'system',
                    'content' : "Your Response content was empty.",
                })
                try:
                    response = chat(
                        model=MODEL,
                        messages=self.messages,
                        tools=self.tools,
                        think=True,
                        options={"num_ctx": CONTEXT_SIZE}
                    )
                    self.messages.append({
                        'role' : response.message.role,
                        'content' : response.message.content,
                        'tool_calls' : response.message.tool_calls
                    })
                except ResponseError as e:
                    if logging:
                        print(f"Response Error: {e}")
                    break
            
            question_result["tokens"] = response.prompt_eval_count
            if logging:
                print(f"This Response used {response.prompt_eval_count} Tokens")

            
            
            if logging:
                print("Thinking: ", response.message.thinking)
                print("Content: ", response.message.content)
            
            


            # Check if there is a tool call
            if response.message.tool_calls:
                # process each tool call
                for call in response.message.tool_calls:
                    # execute tool call
                    if call.function.name in self.available_functions:
                        question_result['calls'] += 1
                        if logging:
                            print(f"Calling {call.function.name} with arguments {call.function.arguments}")
                        try: 
                            result = self.available_functions[call.function.name](**call.function.arguments)     
                        except Exception as e:
                            result = str(e)
                        if logging:
                            print(f"Result: {result}")

                        self.messages.append({'role': 'tool', 'tool_name': call.function.name, 'content': str(result)})
                    else:
                        self.messages.append({'role': 'tool', 'tool_name': call.function.name, 'content' : f"The given function {call.function.name} is Unknown available functions: " + ", ".join(self.available_functions.keys())})
            else:
                question_result['eval_count'] = response.eval_count
                question_result['answer_readable'] = bool(response.message.content)
                question_result['done_reason'] = response.done_reason
                question_result['answer'] = response.message.content
                break
        else:
            if logging:
                print("Stopped after 10 Steps")

        
        question_result['read'] = list(self.visited - visited_before)
        question_result['missing_paths'] = self.missing_path_count
        return question_result


    def search_in_vault(self, word):
        """
        compares the word with the Theme, Titel, Tags and the whole Text and looks for similarities
        Args: word = word to look for
        """
        path = os.path.join(DIRECTORY, r"_tools\verwandte.py")
        process = subprocess.run(
            [sys.executable, path, word],
            capture_output=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        if not process.stdout:
            return f"The search gave an Error: {process.stderr}"
        return process.stdout

    # The Method does not need self thats why its static
    @staticmethod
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
    
    @staticmethod
    def is_path_in_inbox(path):
        """
        Helper Function to check if the given path is in the inbox
        """
        inbox_path = os.path.join(DIRECTORY, r"00-Inbox")
        if os.path.commonpath([inbox_path, path]) == inbox_path:
            return True, path
        
        return False, f"Invalid Path you are only allowed to work in {inbox_path}"

    def read_file(self, path):
        """
        Read a txt file based on a given Path
        Args: path = specifies the path
        """
        # Checks if the Path is allowed
        allowed, path = self.is_path_allowed(path)
        if not allowed:
            return path
        # Checked before the limit, otherwise an invented path is hidden behind the limit message
        if not os.path.isfile(path):
            self.missing_path_count += 1
            return f"The file {path} does not exist. Only use paths from the search results."
        if path in self.visited:
            return "The file was already read and is in the context"
        if self.read_file_count >= MAX_READ_FILE_COUNT:
            return f"You can only read {MAX_READ_FILE_COUNT} Notes per Question. You need to answer the user now based on your acquired information."
        
        
        with open(path, encoding="utf-8", mode="r") as f:
            content = f.read()
            self.visited.add(path)
            self.read_file_count +=1
            # Shorten the given text to reduce context
            if len(content) > 4000:
                content = content[0:4000]
                content = f"The file was to long and shortened: {content}"
                
    
            
            return content

    def write_note(self, path, content):
        """
        Writes a new file based on a given path and a content it is only allowed to write into the inbox folder
        Args: path = specifies the path it needs to be a .md file
        content = specifies the content of the new file
        """
        if not self.user_available:
            return "The User is not available and cannot grant you the permission to write a file. Do not try again, answer the user directly"
        allowed, path = self.is_path_allowed(path)
        if not allowed:
            return path
        allowed, path = self.is_path_in_inbox(path)
        if not allowed:
            return path
        if os.path.exists(path):
            return "The file already exists. Give the user the Information that the file already exists."
        if not path.endswith(".md"):
            return "The file you want to create does not end with .md but it needs to end with .md"
        user_allowance = input(f"The Model wants to write a file to {path} with content \n {content}. \n Do you allow it? [j/n]")
        if user_allowance != "j":
            return "The user didnt allow to write the file. Just write the user what you wanted to write in the file"
        with open(path, "x", encoding="utf-8", ) as f:
            f.write(content)
        return f"Successfully wrote the file {path}"
        
        
    
    def list_directory(self, path="."):
        """
        returns the data of an given directory
        folders end with /
        Args: path = specifies the directory
            if not specified returns the root
        """
        # Checks if the Path is allowed
        allowed, path = self.is_path_allowed(path)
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

    def run(self):
        while True:
            question = input("Du: ")
            if question.strip().lower() == "exit":
                return
            response = self.new_question(question)
            if response['answer']:
                print(response['answer'])
            else:
                print("Empty Response")




if __name__ == "__main__":
    agent = BrainAgent()
    agent.run()

# LEARNINGS
# Ich muss die alte Nachricht mit an die neue anfrage Hängen damit das Model den Kontext Kennt
# Das Modell bekommt die Tool beschreibungen mitübergeben und entscheidet dann selbst welches es will das schickt es dann in der response und dann muss das programm die toolcalls auswerten udn wieder zum modell schicken
# Ich hänge auch das thinking an dadurch wird der context deutlich schneller voll
# Man muss die Ki immer auch begrenzen das sie nur gewollte sachen macht
# A detailed error is important that the ai can correct it self
# I discovered context rot after the ai read those many charackters it forgot what it was talking about and switched the topic
# To Fix that I reduced the read file to maximum 3 files and removed the thinking from the context
# To reduce the amount of global variables changed the brain agent into a class
# A model sometimes writes its content into the thinking instead of the content
# To fix the bug that the response content is only in thinking I checked that edge case and send a message to the model
# Instead of just tell the model that there is an Error you need to say to him whats the solution and what he can do in the error message