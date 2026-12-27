# Setup (Windows PowerShell)

## 1. Set up once
Unzip the folder. Open PowerShell inside it and run:
```
powershell -ExecutionPolicy Bypass -File setup.ps1 -OldFolder "C:\Users\amitk\Downloads\governed-analytics"
```
`-OldFolder` copies your CSV files and key from the old project. Without it, put the 6 CSVs in `data\` yourself.

## 2. Open the app
```
venv\Scripts\activate
streamlit run app/streamlit_app.py
```

## 3. Review the questions (required)
Read `evaluation\answer_key.md`. Add each ID you agree with to `evaluation\approved_ids.txt`, one per line.
These six are unchanged from before and already listed: m01 m03 m06 m07 m11 m15.

## 4. Put your key in llm.env
```
GROQ_API_KEY=your_key
```

## 5. Run the evaluation
Small test, then the dev run with one phrasing per question:
```
python -m evaluation.run_eval --split dev --llm groq --limit 3
python -m evaluation.run_eval --split dev --llm groq --variants 1
python -m evaluation.report
```
When it stops at the daily limit, run the same command again later. Finished runs are kept.

To measure consistency, run the same command with `--variants 3` afterwards. It only adds the missing runs.

## 6. Held-out run, once, at the end
Freeze everything, review the held-out items, then:
```
python -m evaluation.run_eval --split heldout --llm groq --variants 3
python -m evaluation.report
```
Copy the numbers into `README.md` and `CASE_STUDY.md` with the model name and date.
If you change code, prompts, questions or the model, rename the old results file first.
