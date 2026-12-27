"""Génère data.json : 5 pronostics NHL/NBA (modèle Elo, sources gratuites)."""
import json
from datetime import datetime, timedelta, timezone
import requests

NOW = datetime.now(timezone.utc)
YEAR = NOW.year if NOW.month >= 9 else NOW.year - 1
START = datetime(YEAR, 10, 1, tzinfo=timezone.utc)

def get(url):
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return r.json()

def nhl():
    day = START
    while day <= NOW + timedelta(days=2):
        for week in get(f"https://api-web.nhle.com/v1/schedule/{day:%Y-%m-%d}")["gameWeek"]:
            for g in week["games"]:
                if g["gameType"] != 2:  # saison régulière
                    continue
                h, a = g["homeTeam"], g["awayTeam"]
                yield dict(sport="NHL", date=g["startTimeUTC"], home=h["abbrev"], away=a["abbrev"],
                           done=g["gameState"] in ("OFF", "FINAL"), future=g["gameState"] in ("FUT", "PRE"),
                           hs=h.get("score", 0), as_=a.get("score", 0))
        day += timedelta(days=7)

def nba():
    day = START
    while day <= NOW + timedelta(days=2):
        end = day + timedelta(days=6)
        url = ("https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
               f"?dates={day:%Y%m%d}-{end:%Y%m%d}&limit=200")
        for e in get(url).get("events", []):
            if e["season"]["type"] != 2:
                continue
            c = {t["homeAway"]: t for t in e["competitions"][0]["competitors"]}
            st = e["status"]["type"]
            yield dict(sport="NBA", date=e["date"], home=c["home"]["team"]["displayName"],
                       away=c["away"]["team"]["displayName"], done=st["completed"], future=st["state"] == "pre",
                       hs=int(c["home"].get("score") or 0), as_=int(c["away"].get("score") or 0))
        day = end + timedelta(days=1)

def when(g):
    return datetime.fromisoformat(g["date"].replace("Z", "+00:00"))

def analyse(games, k, home_adv):
    """Calcule les notes Elo et vérifie le modèle sur les matchs déjà joués."""
    elo, played, upcoming, tested, won = {}, {}, [], 0, 0
    games = sorted({(g["date"], g["home"]): g for g in games}.values(), key=when)
    for g in games:
        h, a = g["home"], g["away"]
        p = 1 / (1 + 10 ** ((elo.get(a, 1500) - elo.get(h, 1500) - home_adv) / 400))
        enough = min(played.get(h, 0), played.get(a, 0)) >= 10
        if g["done"]:
            home_won = g["hs"] > g["as_"]
            if enough and max(p, 1 - p) >= 0.65:
                tested += 1
                won += (p >= 0.5) == home_won
            delta = k * (home_won - p)
            elo[h], elo[a] = elo.get(h, 1500) + delta, elo.get(a, 1500) - delta
            played[h], played[a] = played.get(h, 0) + 1, played.get(a, 0) + 1
        elif g["future"] and enough and NOW < when(g) < NOW + timedelta(hours=48):
            upcoming.append(dict(sport=g["sport"], date=g["date"], match=f"{a} à {h}",
                                 pick=h if p >= 0.5 else a, prob=round(100 * max(p, 1 - p), 1)))
    return upcoming, {"tested": tested, "won": won}

def main():
    picks, history, errors = [], {}, []
    for name, source, k, adv in (("NHL", nhl, 8, 35), ("NBA", nba, 20, 70)):
        try:
            found, history[name] = analyse(source(), k, adv)
            picks += found
        except (requests.RequestException, KeyError, ValueError) as exc:
            errors.append(f"{name} indisponible")
            print(name, repr(exc))
    if not history:
        raise SystemExit("Aucune source disponible, ancien data.json conservé.")
    picks.sort(key=lambda x: -x["prob"])
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(dict(updated=NOW.isoformat(), picks=picks[:5], history=history, errors=errors),
                  f, ensure_ascii=False, indent=1)
    print(len(picks[:5]), "pronostics", history)

if __name__ == "__main__":
    main()