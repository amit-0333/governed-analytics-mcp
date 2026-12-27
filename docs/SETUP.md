# Setup (Windows PowerShell)

## 1. Set up once
Download the [e-commerce dataset from Kaggle](https://www.kaggle.com/datasets/abhayayare/e-commerce-dataset) (synthetic data) and put the 6 CSV files in `data\`. Then open PowerShell in the project folder and run:
```
powershell -ExecutionPolicy Bypass -File setup.ps1
```

## 2. Open the app
```
venv\Scripts\activate
python -m streamlit run app/streamlit_app.py
```

## 3. Review the questions
Read `evaluation\answer_key.md`. Add each ID you agree with to `evaluation\approved_ids.txt`, one per line.

## 4. Add your API key
Copy `.env.example` to `llm.env` and put your own Groq key in it:
```
GROQ_API_KEY=your_key
```

## 5. Run the evaluation
The repository does not include result files, so this starts a new run. Try a small test first, then the dev run with one phrasing per question:
```
python -m evaluation.run_eval --split dev --llm groq --limit 3
python -m evaluation.run_eval --split dev --llm groq --variants 1
python -m evaluation.report
```
If it stops at the daily limit, run the same command again later. Finished runs are kept.

## 6. Held-out run, once, at the end
Freeze the code, prompts and questions, then run:
```
python -m evaluation.run_eval --split heldout --llm groq --variants 1
python -m evaluation.report
```
If you change code, prompts, questions or the model, rename the old results file first.

## Optional: measure consistency
Run either evaluation command with `--variants 3`. It only adds the missing runs. The reported results do not include this.