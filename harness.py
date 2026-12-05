from ollama import chat
from ollama import ChatResponse


def main():
    messages=[]
    while True:
        
        question = input("Du: ")
        if question =="exit":
            break
        # Adding the new Message of the User to the Context
        messages.append({
            'role' : 'user',
            'content' : question,
        })
        # Sending the Request to the Model
        response: ChatResponse = chat(...)(
            model="qwen3.5:9b",
            messages=messages
        )

        # Adding the Response of the Model to the Context
        messages.append({
            'role' : 'assistant',
            'content' : response['message']['content']
        })
        print(response)
        print(response['message']['content'])

if __name__ == "__main__":
    main()

# LEARNINGS
# Ich muss die alte Nachricht mit an die neue anfrage Hängen damit das Model den Kontext Kennt