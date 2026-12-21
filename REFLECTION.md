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
The code of my part was written by Claude: the Streamlit web app (`app.py`), the script that builds the
15 evaluation contracts and their labels (`eval/build_dataset.py`), and the evaluation script that computes
precision, recall and citation accuracy and compares RAG with the baseline (`eval/run_eval.py`). The contracts
and the first labels were also generated by the agent from a bank of clauses.

My own work was to upload my part to our repository from my account, to check that every file was in the
right folder, and to learn how `app.py`, `eval/build_dataset.py` and `eval/run_eval.py` work so that I can
explain them.
I also ran the full evaluation myself on my laptop. I installed Python, created my own OpenRouter key (7 days,
$1 limit) and ran `python -m eval.run_eval full`. Three free models failed one after another (GLM-5.3 and
INTELLECT-4 with error 429, Nemotron 3 Ultra with a provider outage), and my Wi-Fi dropped twice during the
run. Nemotron 3.5 Lightning finally finished all 30 requests; the run continued from the cache after each
failure, so nothing was lost (DECISIONS 23).

### Where the agent failed and how I noticed
- **Instructions that did not fit my computer.** The agent assumed that Git was installed and that my desktop
  was `C:\Users\...\Desktop`. In fact Git was not installed and my desktop is in OneDrive, so the commands did
  not work. In PowerShell two commands were also joined into one (`git statuscd ..`). I sent screenshots, and
  we switched to uploading the files through the GitHub website.
- **Files in the wrong folder.** On the upload page I added all files at once. From my screenshot the agent
  noticed that the upload went to the root of the repository, where the program would not find the contracts.
  We uploaded each folder separately and checked the path every time.
- **My files stopped working after Aida's changes.** Aida rewrote the analyzer in her own session. The first
  version of my files called it the old way (`language=` instead of `lang=`) and used a file that no longer
  existed. The agent found this by running my files together with her new code and fixed them before I
  uploaded them. Lesson: two people working with two agents on the same code must agree on the interfaces.
- **Labels written by the same agent.** The agent created both the contracts and the "correct answers", and
  also the word list that helps the retriever. On our dataset retrieval reached 100%, which is too good to
  trust, so I checked them myself. I independently labelled c01, c06 and c07 (42 clauses); risky/normal matched in all
of them. But checking the gold articles against adilet.zan.kz, I found that Art. 558 (lease renewal) was a
"correct answer" for eviction without notice in four clauses. It does not fit, so I removed it: the agent's
labels looked right but gave the model points for a wrong article.

### What I would do differently
- Install Python and Git and test them on the first day, not before the defense.
- Agree with my partner from the very beginning about which file belongs to whom.
- Use some real (anonymised) contracts and label them ourselves, not only synthetic ones.

### What I think of the tools
The agent helped me write code quickly and find errors, also from my screenshots. The most difficult part was
that it made assumptions about my computer that turned out to be wrong. I would not trust high results on data
that the agent generated itself without my own check. I would use it again, but I would check the results and
first tell the agent what is installed on my computer.The evaluation result surprised me: without retrieval the model found risky clauses just as well, even with
fewer false alarms, but it cited the correct article in only 5% of cases (with RAG: 93%). So the value of our
AI feature is not finding the problem but explaining it with the right law. The free models were the weakest
part: to get one run I had to try four of them, so for a real product I would pay for a stable model.

_Drafted with Claude from our chat, checked and edited by me._
