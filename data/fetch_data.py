import json
import urllib.request

BASE = "https://valorant-api.com/v1"


def fetch(url):
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.loads(r.read())


def fetch_agents():
    data = fetch(f"{BASE}/agents?isPlayableCharacter=true")
    agents = []
    for a in data["data"]:
        agents.append({
            "uuid":        a["uuid"],
            "name":        a["displayName"],
            "role":        a["role"]["displayName"] if a.get("role") else "Unknown",
            "description": a["description"],
            "icon":        a["displayIcon"],
            "portrait":    a.get("fullPortrait") or a["displayIcon"],
            "abilities":   [
                {"name": ab["displayName"], "description": ab["description"]}
                for ab in a.get("abilities", [])
                if ab.get("displayName")
            ],
        })
    return agents


def fetch_weapons():
    data = fetch(f"{BASE}/weapons")
    weapons = []
    for w in data["data"]:
        stats = w.get("weaponStats") or {}
        ads    = stats.get("adsStats") or {}
        damage = []
        for dr in stats.get("damageRanges", []):
            damage.append({
                "range_m":    f"{dr['rangeStartMeters']}-{dr['rangeEndMeters']}",
                "head":       dr["headDamage"],
                "body":       dr["bodyDamage"],
                "leg":        dr["legDamage"],
            })
        shop = w.get("shopData") or {}
        weapons.append({
            "uuid":         w["uuid"],
            "name":         w["displayName"],
            "category":     w.get("weaponStats", {}) and shop.get("categoryText", "Unknown"),
            "cost":         shop.get("cost", 0),
            "fire_rate":    stats.get("fireRate", 0),
            "magazine":     stats.get("magazineSize", 0),
            "reload_time":  stats.get("reloadTimeSeconds", 0),
            "run_speed":    stats.get("runSpeedMultiplier", 1),
            "wall_pen":     stats.get("wallPenetration", "None"),
            "damage":       damage,
            "icon":         w.get("displayIcon", ""),
        })
    return [w for w in weapons if w["cost"] > 0]


if __name__ == "__main__":
    print("Fetching agents...")
    agents = fetch_agents()
    with open("data/agents.json", "w") as f:
        json.dump(agents, f, indent=2)
    print(f"  Saved {len(agents)} agents")

    print("Fetching weapons...")
    weapons = fetch_weapons()
    with open("data/weapons.json", "w") as f:
        json.dump(weapons, f, indent=2)
    print(f"  Saved {len(weapons)} weapons")
