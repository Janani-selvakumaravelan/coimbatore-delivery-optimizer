# coimbatore_delivery.py
# 🚚 Coimbatore Last-Mile Delivery Route Optimizer
# Uses real road distances + DSA (Graphs, 2-opt) + Interactive Map


import requests
import math
import folium
from typing import List, Tuple

# === COIMBATORE LOCATIONS ===
locations = [
    {"id": 0, "name": "Gandhipuram",     "lat": 11.0168, "lon": 76.9558},
    {"id": 1, "name": "RS Puram",        "lat": 11.0281, "lon": 76.9515},
    {"id": 2, "name": "Peelamedu",       "lat": 11.0044, "lon": 77.0005},
    {"id": 3, "name": "Singanallur",     "lat": 11.0474, "lon": 76.9828},
    {"id": 4, "name": "Ukkadam",         "lat": 11.0209, "lon": 76.9725},
    {"id": 5, "name": "Saibaba Colony",  "lat": 11.0347, "lon": 76.9850},
    {"id": 6, "name": "Lakshmi Mill",    "lat": 11.0133, "lon": 76.9675},
    {"id": 7, "name": "Karanampettai",   "lat": 11.0405, "lon": 76.9378},
    {"id": 8, "name": "Tatabad",         "lat": 11.0200, "lon": 76.9800},
    {"id": 9, "name": "Ram Nagar",       "lat": 11.0377, "lon": 76.9975},
    {"id": 10, "name": "Saravanampatti", "lat": 10.9883, "lon": 76.9556},
    {"id": 11, "name": "Metropolitan",   "lat": 11.0010, "lon": 76.9750},
    {"id": 12, "name": "Brookefields",   "lat": 11.0220, "lon": 76.9950},
    {"id": 13, "name": "Cantonment",     "lat": 11.0440, "lon": 76.9600},
    {"id": 14, "name": "Kuniyamuthur",   "lat": 10.9700, "lon": 76.9200}
]

# === FALLBACK: HAVERSINE DISTANCE (km) ===
def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 2)

# === GET ROAD DISTANCE VIA OSRM ===
def get_road_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> Tuple[float, float]:
    url = f"http://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?overview=false&annotations=false"
    try:
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            distance_km = round(data['routes'][0]['distance'] / 1000, 2)
            duration_min = round(data['routes'][0]['duration'] / 60, 2)
            return distance_km, duration_min
        else:
            print(f"OSRM Error: {response.status_code}")
            return haversine_distance(lat1, lon1, lat2, lon2), 0
    except Exception as e:
        print(f"Request failed: {e}")
        return haversine_distance(lat1, lon1, lat2, lon2), 0

# === BUILD DISTANCE MATRIX ===
def build_distance_matrix(selected_ids: List[int]) -> Tuple[List[List[float]], dict]:
    n = len(selected_ids)
    dist_matrix = [[0.0] * n for _ in range(n)]
    id_to_index = {loc_id: i for i, loc_id in enumerate(selected_ids)}
    
    print("\n🔍 Fetching real road distances...\n")
    
    for i in range(n):
        for j in range(i + 1, n):
            loc1 = locations[selected_ids[i]]
            loc2 = locations[selected_ids[j]]
            dist, time = get_road_distance(loc1["lat"], loc1["lon"], loc2["lat"], loc2["lon"])
            dist_matrix[i][j] = dist
            dist_matrix[j][i] = dist
            print(f"🛣️  {loc1['name']} ↔ {loc2['name']}: {dist} km")
    
    return dist_matrix, id_to_index

# === NEAREST NEIGHBOR HEURISTIC ===
def nearest_neighbor_route(dist_matrix: List[List[float]], start_idx: int = 0) -> Tuple[List[int], float]:
    n = len(dist_matrix)
    if n == 1:
        return [0, 0], 0.0
    visited = [False] * n
    route = [start_idx]
    visited[start_idx] = True
    total_dist = 0.0
    current = start_idx
    for _ in range(n - 1):
        nearest = -1
        min_dist = float('inf')
        for j in range(n):
            if not visited[j] and dist_matrix[current][j] < min_dist:
                min_dist = dist_matrix[current][j]
                nearest = j
        route.append(nearest)
        total_dist += dist_matrix[current][nearest]
        visited[nearest] = True
        current = nearest
    total_dist += dist_matrix[current][start_idx]
    route.append(start_idx)
    return route, total_dist

# === 2-OPT OPTIMIZATION ===
def two_opt_route(route: List[int], dist_matrix: List[List[float]]) -> Tuple[List[int], float]:
    best_route = route[:]
    improved = True
    total_dist = sum(dist_matrix[best_route[i]][best_route[i+1]] for i in range(len(best_route) - 1))
    
    while improved:
        improved = False
        for i in range(1, len(best_route) - 2):
            for k in range(i + 1, len(best_route) - 1):
                new_route = best_route[:i] + best_route[i:k+1][::-1] + best_route[k+1:]
                new_dist = sum(dist_matrix[new_route[i]][new_route[i+1]] for i in range(len(new_route) - 1))
                if new_dist < total_dist:
                    best_route = new_route
                    total_dist = new_dist
                    improved = True
    return best_route, total_dist

# === PRINT FINAL ROUTE ===
def print_final_route(route_indices: List[int], selected_ids: List[int], total_distance: float):
    print("\n" + "="*50)
    print("🚚 FINAL OPTIMIZED DELIVERY ROUTE (COIMBATORE)")
    print("="*50)
    
    route_names = [locations[selected_ids[idx]]["name"] for idx in route_indices]
    print(" → ".join(route_names))
    
    print(f"\n✅ Total Road Distance: {total_distance:.2f} km")
    print(f"📍 Number of Stops: {len(route_names) - 2}")
    print("\n💡 This route minimizes fuel and delivery time using DSA optimization.")

# === PLOT ROUTE ON INTERACTIVE MAP ===
def plot_route_on_map(selected_ids: List[int], route_indices: List[int], dist_matrix: List[List[float]]):
    center = locations[selected_ids[0]]
    m = folium.Map(location=[center["lat"], center["lon"]], zoom_start=12)
    
    # Add pins
    for loc in locations:
        if loc["id"] in selected_ids:
            color = "red" if loc["id"] == selected_ids[route_indices[0]] else "blue"
            folium.CircleMarker(
                [loc["lat"], loc["lon"]],
                radius=10,
                color=color,
                fill=True,
                fill_color=color,
                popup=loc["name"],
                tooltip=loc["name"]
            ).add_to(m)
    
    # Add route lines
    for i in range(len(route_indices) - 1):
        idx1 = route_indices[i]
        idx2 = route_indices[i+1]
        name1 = locations[selected_ids[idx1]]["name"]
        name2 = locations[selected_ids[idx2]]["name"]
        lat1, lon1 = locations[selected_ids[idx1]]["lat"], locations[selected_ids[idx1]]["lon"]
        lat2, lon2 = locations[selected_ids[idx2]]["lat"], locations[selected_ids[idx2]]["lon"]
        dist = dist_matrix[idx1][idx2]
        
        folium.PolyLine(
            [[lat1, lon1], [lat2, lon2]],
            color="green",
            weight=5,
            opacity=0.8,
            popup=f"{name1} → {name2}: {dist} km"
        ).add_to(m)
        
        folium.Marker(
            [(lat1 + lat2)/2, (lon1 + lon2)/2],
            icon=folium.DivIcon(html=f"<div style='font-size: 10px; color: green; font-weight: bold;'>{dist}km</div>")
        ).add_to(m)
    
    m.save("coimbatore_route_map.html")
    print("\n🌍 Map saved as 'coimbatore_route_map.html'")
    print("✅ Open it in your browser to see the route!")

# === GET USER INPUT ===
def get_user_selection() -> List[int]:
    print("📍 AVAILABLE LOCATIONS IN COIMBATORE:\n")
    for loc in locations:
        print(f"{loc['id']:2d}. {loc['name']}")
    
    print("\n📌 Enter delivery location IDs (comma-separated, e.g., 0,2,5):")
    while True:
        try:
            selected = input("👉 ").strip()
            print(f"DEBUG: You entered → {selected}")
            selected_ids = list(map(int, selected.split(',')))
            valid_ids = {loc["id"] for loc in locations}
            if all(sid in valid_ids for sid in selected_ids) and len(selected_ids) >= 1:
                return selected_ids
            else:
                print("❌ Invalid ID(s). Use only numbers from the list.")
        except Exception as e:
            print(f"❌ Invalid input. Use numbers separated by commas. Error: {e}")

# === MAIN ===
def main():
    print("🎯 Coimbatore Delivery Route Optimizer")
    print("Plan the shortest delivery route using real road distances.\n")
    
    selected_ids = get_user_selection()
    
    if len(selected_ids) == 1:
        print("⚠️  Only one location selected. Route: Depot → Here → Depot")
    
    dist_matrix, _ = build_distance_matrix(selected_ids)
    
    init_route, init_dist = nearest_neighbor_route(dist_matrix)
    final_route, final_dist = two_opt_route(init_route, dist_matrix)
    
    print_final_route(final_route, selected_ids, final_dist)
    plot_route_on_map(selected_ids, final_route, dist_matrix)
    
    import webbrowser
    webbrowser.open("coimbatore_route_map.html")

if __name__ == "__main__":
    main()