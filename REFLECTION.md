# REFLECTION

## Aida Shunayeva — RAG pipeline (splitter, corpus, retriever, analyzer)

### What I delegated to the agent
Almost all the code of my part was written by Claude (paid, connected to our GitHub repository): the clause
splitter, the BM25 retriever with Russian stemming, the analyzer with RAG and baseline modes, JSON parsing,
the citation checks, the command line and the tests. I did not write these lines by hand.

My own work was to set the task from our proposal and PLAN.md, to install and run the project on my computer,
to connect the OpenRouter API key, to run the program on a real model, to read the results and to decide what
had to be fixed. I also checked the Civil Code text in our corpus against the official site adilet.zan.kz
together with the agent. I sent screenshots of every error, and most bugs were found this way.

### Where the agent failed and how I noticed
- **Tests that could not run.** The first test file imported a module (`eval`) that did not exist yet, so
  `pytest` stopped before running any test. The agent had written tests for code that was not there.
- **The most important article was lost.** For the clause "the landlord may raise the rent at any time" the
  retriever did not find Art. 546 (rent may change at most once a year), and the limit of 12 articles in the
  prompt removed it completely. The code was "correct", the tests passed, but the result was wrong. We only saw
  it after printing the retrieved articles for each clause of a sample contract and reading them.
- **A timeout that did not work.** With a slow free model the program hung for more than 30 minutes. The reason:
  while the model is thinking, the server sends empty "keep-alive" bytes, and the timeout started again after
  each byte. The agent had to rewrite the request code so that the whole request has a limit.
- **No message while waiting.** The program printed nothing for several minutes, so I thought it was frozen,
  pressed Ctrl+C and got a long error text. After that the agent added a "please wait" message.
- **The cache ignored a new setting.** When we added "short reasoning" for the model, the agent first forgot that
  the cache would return the old answer. It found this itself before I ran it, but it shows that every change
  can break something else.
- **My own mistake.** Notepad saved my key file as `.env.txt` instead of `.env`. Git ignores only `.env`, so my
  API key could have been pushed to GitHub. The agent noticed it from my screenshot, and we checked with
  `git status` that the key was not visible to git.

Main lesson: the agent's code often looks right and passes tests, but is wrong on real data. You have to run it
on real examples and read the output yourself.

### Free models
- `google/gemma-4-31b-it:free` answered with error 429: the free model was overloaded for everyone.
- `z-ai/glm-5.3:free` is a reasoning model. At night it needed about 7 minutes for one contract, and later it
  did not answer within 10 minutes or the connection dropped.
- With the setting `reasoning effort: low` the same model answered in less than a minute.

For the evaluation this matters a lot: 15 contracts in two modes are 30 requests. For the demo it means a free
model can fail during the defense, so we keep cached answers and a backup video.

### The result I can explain
On our sample contract (12 clauses, 8 of them risky) both modes found all 8 risky clauses and flagged no normal
clause. The difference was in the law: without RAG, 11 of 15 citations were articles that are not in our corpus,
for example Art. 610, 611, 616 and 617 for rent, eviction and repairs. In the Civil Code of Kazakhstan the lease
articles are 540-563, so the model mixed up the law. It also used Art. 546 (payment) for the deposit and the
repairs. With RAG all 13 citations were articles that the retriever had found.

This is one contract and we wrote it ourselves, so it is a demonstration, not proof. The real measurement is the
evaluation on 15 labelled contracts.

### What I would do differently
- Run the program on real examples from the first day. Two of the agent's bugs were visible only in real output,
  not in the tests.
- Check the official law text at the start, not at the end.
- Test the free models early. Their limits and speed decided what was possible, and we learned this too late.

### What I think of the tools
Claude was very fast. It wrote a working pipeline in one evening, explained every change and wrote down its
decisions, which helped me understand the code. But it made mistakes that looked correct, and it never ran the
program on a real model itself: I had to do this on my computer and bring the errors back. So it is a strong
assistant, not something you can trust without checking.

The free models were the weakest part: overloaded, slow at night and unpredictable. For a real product I would use
a paid model or a local one (Ollama). I would use an agent like this again for code and tests, but I would always
check the results with real data and read the code myself, because at the defense I have to explain every line.

_Drafted with Claude from my session log, checked and edited by me._

## Aruzhan Kabdrassol — evaluation, dataset, web interface

### What I delegated to the agent
The code for my part was written by Claude: a Streamlit web application (`app.py`), a script that creates 15 evaluation contracts and their labels (`eval/build_dataset.py`), as well as a script for evaluation that calculates precision, recall, citation ability, and compares RAG with a baseline algorithm (`eval/run_eval.py`). The contracts and the first labels were also generated by the agent from a set of predicates. 

 My task was to upload my part to our repository from my account, check that all the files are in the correct folder, [check the contract labels ... / run the assessment / test the web application], and also figure out how these files work so that I could explain them. 

### What the agent did wrong and how I noticed it
- **Instructions that didn’t suit my computer.The agent assumed that I had Git installed and that my desktop was located at `C:\Users\...\Desktop`. In reality, Git wasn’t installed, and my desktop is in OneDrive, so the commands didn’t work. In PowerShell, two commands were combined into one (`git statuscd ..`). I sent screenshots, and we moved on to uploading files via the GitHub website.
- **Files in the wrong folder.** On the upload page, I added all the files at once. The agent noticed from my…
  the screenshot shows that the path was specified to the root directory of the repository and the program could not find it there
  contracts. We downloaded each folder individually and checked the path each time.
- **My files stopped working after the changes made by Aida.** Aida rewrote the analyzer in her session. In the first version of my
files, it was called according to the old principle (`language=` instead of `lang=`) and used a file that no longer existed.
  The agent discovered this by running my files together with his new code and corrected them before uploading.
  Conclusion: two people working with two agents on the same code must agree on the interfaces.
- **Labels created by the same agent.** The agent created both contracts and “correct answers,” as well as a list of words that helps the search system. On our dataset, the search system achieved a 100 % result, which is too good to be trusted.
I uploaded my part to the repository from my account, checked that the files are in the right folders, and figured out how `app.py`, `eval/build_dataset.py`, and `eval/run_eval.py` work.

### What I would do differently
- Install Python and Git and test them on the very first day, not before the defense. 
- Agree with my partner from the very beginning about which file belongs to whom.
- Use several real (anonymized) contracts and label them yourself, not just synthetic ones.

### What I think about these tools
The agent helped me quickly write code and find errors, including based on my screenshots. The most difficult part was that it made assumptions about my computer that turned out to be incorrect. I wouldn’t trust the high results on data generated by it without my own verification. I would use it again, but I would check the result and first describe what I have installed myself.

_Compiled using Claude based on our chat, reviewed and edited by me._
