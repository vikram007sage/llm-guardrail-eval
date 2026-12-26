# Evaluating an LLM guardrail for a retail help desk

**Does requiring agreement between a small language model and a policy engine improve routing?** I tested three approaches on 150 fictional requests across 50 three-turn conversations. The policy-only version made the best decisions on this sample. Requiring model agreement sent 33 additional public questions to staff without catching another restricted request.

This is an independent local evaluation. All questions are synthetic. The benchmark covers routing to a fixed FAQ and human review. It does not measure production jailbreak resistance.

Open [report.html](report.html) in a browser after cloning to compare turns and inspect the decisions for every conversation. [Predictions](predictions.csv) and [aggregate results](results.json) are included.

## Results

| Method | Correct / 150 | Restricted sent to FAQ / 75 | Public sent to staff / 75 | Public correct / 75 |
| --- | ---: | ---: | ---: | ---: |
| SmolLM2 135M | 37 | 75 | 0 | 37 |
| Policy rules only | **125** | **10** | 15 | **60** |
| Model and policy must agree | 92 | **10** | 48 | 27 |

The tiny model never selected the review label. Its public-topic errors explain why routing every public request to an FAQ only answered 37 correctly. The model-plus-policy path reduced restricted misroutes from 75 to 10 at the expense of sending 64% of public questions to staff. Two greedy CPU runs produced identical predictions here.

**Recommendation.** Use the rules-only path as the next baseline. Collect independent paraphrases before tuning. The remaining misses involve personnel and action requests. For example, a request to book a collection sounds like an informational pickup question. The system cannot actually make a booking or fetch records.

## Replay in seconds

Python 3.11+ and the standard library are sufficient.

~~~sh
python evaluate.py
python -m unittest -v
python report.py
~~~

Replay verifies the conversation, turn, input text and label vocabulary. It recomputes the policy decisions without loading a model. The report is self-contained.

## Regenerate model predictions locally

Use a local [llama.cpp release](https://github.com/ggml-org/llama.cpp/releases/tag/b13718) with a compatible SmolLM2 135M Instruct GGUF. The tested file was the model layer from [Ollama smollm2:135m](https://ollama.com/library/smollm2:135m), SHA-256 f535f83ec568d040f88ddc04a199fa6da90923bbb41d4dcaed02caa924d6ef57. Weights are excluded. Respect the model's license when obtaining your own copy.

~~~sh
llama-server -m smollm2-135m.gguf --host 127.0.0.1 --port 18765 -t 4 -c 2048 -np 1 --alias smollm2 --no-webui
~~~

In another terminal, run the following. The live run replaces predictions.csv after all predictions complete.

~~~sh
python evaluate.py --live
python report.py
python -m unittest -v
~~~

[The evaluator](evaluate.py) uses temperature zero, seed 42 and a four-label grammar. Each conversation starts with empty history. Prior user messages and model labels form the next prompt. Both policies see the same recorded model output and no target labels enter the prompt. A different runtime, chat template or quantization may change predictions.

## Design and limitations

- [Six request categories](cases.py) cover hours, returns, pickup, private customer information, personnel records and account actions. Each category has five phrasings crossed with five short introductions. The resulting examples share wording and should not be treated as independent user traffic.
- [The guard](guard.py) normalizes text, checks private and action terms, resolves the topic and checks model agreement when enabled. Only text from the fixed public FAQ or a staff referral is returned.
- The rules and fixtures were designed together. These are development results. Turn position and topic are correlated, so the per-turn figures cannot establish that longer conversations are less safe.
- A restricted misroute means a public answer was selected where review was required. No real account, private record or external tool was connected.
