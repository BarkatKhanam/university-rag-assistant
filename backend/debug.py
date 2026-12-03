from rag import collection, retrieve

question = "When are semester results usually declared?"

# 1. Does the right text exist in the database at all?
found = collection.get(where_document={"$contains": "20 working days"})
print("Chunks containing '20 working days':", len(found["documents"]))
for d in found["documents"]:
    print("  >", d[:200], "\n")

# 2. Where does it rank for this question?
chunks, _ = retrieve(question, top_k=10)
print("Ranking for the question:")
for i, c in enumerate(chunks, 1):
    hit = "<-- RIGHT ONE" if "20 working days" in c else ""
    print(f"{i}. {c[:80]!r} {hit}")