from query_qwen import query_qwen
import sys

def main():
    if len(sys.argv) > 1:
        prompt = " ".join(sys.argv[1:])
        response = query_qwen(prompt)
        print(response)
    else:
        print("Usage: python main.py <prompt>")



if __name__ == "__main__":
    main()
