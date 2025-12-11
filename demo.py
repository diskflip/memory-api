import requests

BASE_URL = "https://jwi5433-memory-api.hf.space"

def main():
    print("MEMORY API DEMO")
    print("-" * 50)
    
    try:
        requests.get(f"{BASE_URL}/health")
    except requests.exceptions.ConnectionError:
        print("\nAPI not found")
        return
    
    print("\nExample context added to /process:\n")
    
    conversation = """Hi, I'm John, I'm 33 and I work as a software engineer in Colorado.
I have a dog named Herbie and I'm very allergic to bee stings.
My wife's birthday is October 12th, and we love hiking together and playing video games.
I also like to go fishing, watch shows, and go to the movies."""
    
    print(conversation)
    print("\n" + "-" * 50)
    
    response = requests.post(f"{BASE_URL}/process", json={"text": conversation})
    data = response.json()

    extracted = sorted(data["extracted"], key=lambda x: x["importance"], reverse=True)
    
    print(f"\nExtracted {len(data['extracted'])} memories:\n")
    for mem in extracted:
        stored = "stored" if mem["importance"] >= 0.4 else "skipped"
        print(f"  {mem['importance']:.2f}  {mem['memory'][:45]:<45}  ({stored})")
    
    print(f"\n{data['stored_count']} memories saved to database")
    
    print("\n" + "-" * 50)
    print("Searching with /recall:\n")
    
    queries = [
        "What are some things John should avoid for his safety?",
        "Does John have any pets?",
        "Are there any upcoming important dates John should know about?",
        "What are John's favorite hobbies?"
    ]
    
    for query in queries:
        print(f"  \"{query}\"")
        response = requests.post(f"{BASE_URL}/recall", json={"query": query, "limit": 3})
        memories = response.json().get("memories", [])
        for mem in memories:
            print(f"    -> {mem['content']} ({mem['similarity']*100:.0f}%)\n")
    
    print("-" * 50)
    print("Feel free to ask your own question (or 'quit'):\n")
    
    while True:
        query = input("> ").strip()
        if query.lower() == "quit":
            break
        if not query:
            continue
            
        response = requests.post(f"{BASE_URL}/recall", json={"query": query, "limit": 3})
        for mem in response.json().get("memories", []):
            print(f"  {mem['content']:<45} {mem['similarity']*100:.0f}%")
        print()

    print("\nDeleting db..")
    requests.delete(f"{BASE_URL}/memories")
    print("success")


if __name__ == "__main__":
    main()
