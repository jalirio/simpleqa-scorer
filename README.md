SimpleQA Scorer

Personal experiments with Inspect AI and the SimpleQA benchmark, evaluating smaller language models for learning purposes.

The original example uses an LLM-based scorer. In my experiments, smaller models proved insufficiently capable of reliably evaluating their own answers.

So, I implemented a deterministic scorer using regular expressions to evaluate model responses.

