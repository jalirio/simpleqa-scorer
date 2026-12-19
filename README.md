# SimpleQA Scorer

This code implements a deterministic scorer using regular expressions to evaluate model responses.

The original SimpleQA uses an LLM-based scorer.
In my experiments, smaller models proved insufficiently capable of reliably evaluating their own answers.  
With this scorer, most of the false-positive correct answers were eliminated.
The benchmark execution is also faster, since a Python-based scoring avoids additional LLM calls.

Framework: Inspect AI  
Benchmark: Simple QA

