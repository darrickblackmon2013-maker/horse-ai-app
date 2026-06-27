# HorseAI

Phone-friendly horse racing value-bet dashboard.

## Local run

```bash
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000

## Deploy on Render

1. Upload this folder to a GitHub repository.
2. Go to Render > New > Web Service.
3. Connect the GitHub repo.
4. Build Command: `pip install -r requirements.txt`
5. Start Command: `gunicorn app:app`
6. Click Deploy.
7. Open the Render public URL on your phone.

## Data

The current version uses demo data in `data/races.json` and includes a manual odds update page. The next upgrade is connecting a licensed live racing data source.
