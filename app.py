from flask import Flask, render_template, request, jsonify
from pathlib import Path
import json, math, os, datetime

app = Flask(__name__)
DATA = Path(__file__).parent / 'data' / 'races.json'


def load_data():
    with open(DATA, 'r', encoding='utf-8') as f:
        return json.load(f)


def frac_to_decimal(odds):
    try:
        if '-' in odds:
            a,b = odds.split('-')
            return float(a)/float(b)
        return float(odds)
    except Exception:
        return 0.0


def implied_prob(odds):
    d = frac_to_decimal(odds)
    return 1/(d+1) if d >= 0 else 0


def normalize_race(race):
    horses = [h for h in race['horses'] if not h.get('scratched', False)]
    # blend built-in factors into one score
    for h in horses:
        speed = h.get('speed',70)
        form = h.get('form',70)
        class_fit = h.get('class_fit',70)
        pace = h.get('pace',70)
        jt = h.get('jockey_trainer',70)
        h['raw_score'] = round(speed*.30 + form*.22 + class_fit*.18 + pace*.15 + jt*.15, 2)
    total = sum(h['raw_score'] for h in horses) or 1
    for h in horses:
        h['model_prob'] = h['raw_score']/total
        h['market_prob'] = implied_prob(h.get('odds','0-1'))
        h['edge'] = h['model_prob'] - h['market_prob']
        d = frac_to_decimal(h.get('odds','0-1'))
        h['ev'] = (h['model_prob'] * d) - (1 - h['model_prob'])
        # fractional Kelly: conservative 25% Kelly, capped
        if d > 0:
            full_kelly = ((d * h['model_prob']) - (1 - h['model_prob'])) / d
            h['stake_units'] = max(0, min(round(full_kelly * 0.25 * 10, 2), 2.0))
        else:
            h['stake_units'] = 0
        h['recommendation'] = 'BET' if h['edge'] > .035 and h['ev'] > 0 else 'PASS'
    race['horses'] = sorted(horses, key=lambda x: (x['recommendation']=='BET', x['edge']), reverse=True)
    return race

@app.route('/')
def home():
    data = load_data()
    races = [normalize_race(r) for r in data['races']]
    best = []
    for r in races:
        bets = [h for h in r['horses'] if h['recommendation']=='BET']
        if bets:
            best.append({'race': r, 'horse': bets[0]})
    return render_template('index.html', races=races, best=best, updated=data['updated'])

@app.route('/race/<race_id>')
def race_page(race_id):
    data = load_data()
    race = next((r for r in data['races'] if r['id'] == race_id), None)
    if not race:
        return 'Race not found', 404
    return render_template('race.html', race=normalize_race(race), updated=data['updated'])

@app.route('/api/races')
def api_races():
    data = load_data()
    return jsonify({'updated': data['updated'], 'races': [normalize_race(r) for r in data['races']]})

@app.route('/update-odds', methods=['GET','POST'])
def update_odds():
    data = load_data()
    if request.method == 'POST':
        race_id = request.form.get('race_id')
        horse_name = request.form.get('horse_name')
        odds = request.form.get('odds')
        for r in data['races']:
            if r['id'] == race_id:
                for h in r['horses']:
                    if h['name'] == horse_name:
                        h['odds'] = odds
        data['updated'] = datetime.datetime.now().strftime('%Y-%m-%d %I:%M %p')
        with open(DATA, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
    return render_template('update.html', races=[normalize_race(r) for r in data['races']], updated=data['updated'])

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
