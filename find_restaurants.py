import os
import sys
import requests
import json
import math
from dotenv import load_dotenv

def get_coordinates(api_key, address):
    """
    Geocodes an address to get latitude and longitude.
    """
    base_url = "https://maps.googleapis.com/maps/api/geocode/json"
    params = {
        "address": address,
        "key": api_key
    }
    
    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        data = response.json()
        
        if data['status'] == 'OK':
            location = data['results'][0]['geometry']['location']
            return location['lat'], location['lng']
        else:
            print(f"Geocoding error: {data['status']}")
            if 'error_message' in data:
                print(data['error_message'])
            return None, None
    except Exception as e:
        print(f"Error connecting to Geocoding API: {e}")
        return None, None

def get_viewport(lat, lng, radius_meters):
    """
    Calculates a viewport (bounding box) given a center and radius.
    Returns dictionaries for 'low' (SW) and 'high' (NE) coordinates.
    """
    # Earth's radius in meters
    R = 6378137

    # Coordinate offsets in radians
    dn = radius_meters
    de = radius_meters

    # Coordinate offsets in degrees
    dLat = dn / R
    dLon = de / (R * math.cos(math.pi * lat / 180))

    # OffsetPosition, decimal degrees
    lat_min = lat - dLat * 180 / math.pi
    lat_max = lat + dLat * 180 / math.pi
    lon_min = lng - dLon * 180 / math.pi
    lon_max = lng + dLon * 180 / math.pi

    return {
        "low": {"latitude": lat_min, "longitude": lon_min},
        "high": {"latitude": lat_max, "longitude": lon_max}
    }

def calculate_distance(lat1, lon1, lat2, lon2):
    """
    Calculates the Haversine distance between two points in meters.
    """
    R = 6371000 # Earth radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2)**2 + \
        math.cos(phi1) * math.cos(phi2) * \
        math.sin(delta_lambda / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c

def find_text_search(api_key, lat, lng, query, radius=10000, max_total=60): # Google API limit is usually 60 per query
    """
    Finds places using the Places API (New) Text Search.
    Endpoint: https://places.googleapis.com/v1/places:searchText
    """
    url = "https://places.googleapis.com/v1/places:searchText"
    
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "places.name,places.displayName,places.rating,places.userRatingCount,places.formattedAddress,places.location,nextPageToken,places.editorialSummary,places.generativeSummary,places.primaryTypeDisplayName,places.primaryType,places.types"
    }
    
    all_places = []
    page_token = None
    
    viewport = get_viewport(lat, lng, radius)

    # Loop until we hit max_total or no more pages
    while len(all_places) < max_total:
        payload = {
            "textQuery": query,
            "locationRestriction": {
                "rectangle": viewport
            },
            "languageCode": "en",
            "maxResultCount": 20 
        }
        
        if page_token:
            payload["pageToken"] = page_token
            
        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            
            places = data.get('places', [])
            if not places:
                break
                
            all_places.extend(places)
            
            page_token = data.get('nextPageToken')
            
            if not page_token:
                break
                
        except Exception as e:
            print(f"Error connecting to Places API (New) Text Search: {e}")
            try:
                 if 'response' in locals() and response:
                     print(response.text)
            except:
                pass
            break
            
    return all_places[:max_total]

def generate_map_html(api_key, center_lat, center_lng, places, radius_meters):
    """
    Generates an HTML file with an interactive Google Map.
    """
    # Prepare markers data safely
    markers_data = []
    for place in places:
        loc = place.get('location', {})
        lat = loc.get('latitude')
        lng = loc.get('longitude')
        name_obj = place.get('displayName', {})
        name = name_obj.get('text', 'Unknown Place').replace("'", "\\'") # Escape quotes
        
        # Get extra info for marker tooltip or simple display
        # keeping marker title simple for now to avoid JS syntax errors with newlines
        
        if lat and lng:
            markers_data.append(f"{{lat: {lat}, lng: {lng}, title: '{name}'}}")
    
    markers_js = "[" + ",".join(markers_data) + "]"

    html_content = f"""<!DOCTYPE html>
<html>
  <head>
    <title>Nearby Places Map</title>
    <script src="https://polyfill.io/v3/polyfill.min.js?features=default"></script>
    <script type="module" src="./index.js"></script>
  </head>
  <body>
    <div id="map" style="height: 100vh; width: 100%;"></div>
    <script>
      (g=>{{var h,a,k,p="The Google Maps JavaScript API",c="google",l="importLibrary",q="__ib__",m=document,b=window;b=b[c]||(b[c]={{}});var d=b.maps||(b.maps={{}}),r=new Set,e=new URLSearchParams,u=()=>h||(h=new Promise(async(f,n)=>{{await (a=m.createElement("script"));e.set("libraries",[...r]+"");for(k in g)e.set(k.replace(/[A-Z]/g,t=>"_"+t[0].toLowerCase()),g[k]);e.set("callback",c+".maps."+q);a.src=`https://maps.googleapis.com/maps/api/js?`+e;d[q]=f;a.onerror=()=>h=n(Error(p+" could not load."));a.nonce=m.querySelector("script[nonce]")?.nonce||"";m.head.append(a)}}));d[l]?console.warn(p+" only loads once. Ignoring:",g):d[l]=(f,...n)=>r.add(f)&&u().then(()=>d[l](f,...n))}})
        ({{key: "{api_key}", v: "weekly"}});

      async function initMap() {{
        const {{ Map }} = await google.maps.importLibrary("maps");
        const {{ AdvancedMarkerElement }} = await google.maps.importLibrary("marker");

        const center = {{ lat: {center_lat}, lng: {center_lng} }};
        const map = new Map(document.getElementById("map"), {{
          center: center,
          zoom: 12,
          mapId: "DEMO_MAP_ID", // Required for Advanced Markers
        }});

        // Draw Search Radius Circle
        new google.maps.Circle({{
            strokeColor: "#0000FF",
            strokeOpacity: 0.8,
            strokeWeight: 2,
            fillColor: "#0000FF",
            fillOpacity: 0.1,
            map,
            center: center,
            radius: {radius_meters},
        }});

        // User Location Marker
        new AdvancedMarkerElement({{
            map,
            position: center,
            title: "You are here",
        }});

        // Places Markers
        const places = {markers_js};
        places.forEach((place) => {{
            new AdvancedMarkerElement({{
                map,
                position: place,
                title: place.title,
            }});
        }});
      }}

      initMap();
    </script>
  </body>
</html>"""

    try:
        with open("map.html", "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"Map generated: {os.path.abspath('map.html')}")
    except Exception as e:
        print(f"Error generating map: {e}")

def main():
    # 0. Load Environment Variables
    load_dotenv()

    # 1. Configuration
    api_key = os.environ.get("GOOGLE_MAPS_API_KEY")
    if not api_key:
        print("Error: GOOGLE_MAPS_API_KEY environment variable not set.")
        print("Please check your .env file.")
        return

    address = "Juan Sebastián Bach 5526, buenos aires"
    queries = ["necklace", "collar", "accessory", "accesorio"]
    radius_km = 8
    radius_meters = radius_km * 1000
    
    print(f"Finding {queries} near: {address} (within {radius_km}km)...\n")

    # 2. Get Coordinates
    lat, lng = get_coordinates(api_key, address)
    if lat is None:
        print("Could not find coordinates for the address.")
        return
    
    print(f"Location found: {lat}, {lng}\n")

    # 3. Find Places (Multi-Query)
    all_places_map = {} # deduplication by 'name' (resource id)

    for q in queries:
        print(f"Searching for '{q}'...")
        # Fetch up to 60 per query (API Max)
        places = find_text_search(api_key, lat, lng, q, radius_meters, max_total=60)
        print(f"  Found {len(places)} results.")
        
        for p in places:
            # Check distance strictly (API returns box, we want circle)
            # User requested "no need exact", so we accept the box results.
            loc = p.get('location', {})
            p_lat = loc.get('latitude')
            p_lng = loc.get('longitude')
            
            # Use the resource name (e.g. places/ChIJ...) as unique ID
            p_id = p.get('name') 
            if p_id and p_id not in all_places_map:
                all_places_map[p_id] = p
            elif not p_id:
                # Fallback if no name, though unlikely
                all_places_map[str(p)] = p
    
    merged_places = list(all_places_map.values())
    
    if not merged_places:
        print("No places found for any query.")
        return

    # Filter and Sort clientside
    # Sort by review count descending (POPULARITY) as requested
    sorted_places = sorted(
        merged_places, 
        key=lambda x: x.get('userRatingCount', 0), 
        reverse=True
    )

    # 4. Display Results
    print(f"\n{'REVIEWS':<10} {'RATING':<8} {'NAME'}")
    print("-" * 60)
    
    # Show ALL results (or a very high number)
    for r in sorted_places: 
        name_obj = r.get('displayName', {})
        name = name_obj.get('text', 'Unknown')
        rating = r.get('rating', 'N/A')
        reviews = r.get('userRatingCount', 0)
        address = r.get('formattedAddress', 'No address')
        
        # Details
        primary_type_obj = r.get('primaryTypeDisplayName', {})
        primary_type = primary_type_obj.get('text', r.get('primaryType', ''))
        
        # Summaries
        editorial = r.get('editorialSummary', {}).get('text')
        generative = r.get('generativeSummary', {}).get('overview', {}).get('text')
        summary = editorial if editorial else generative
        if not summary:
            summary = ""
        
        # Types
        types = r.get('types', [])
        types_str = ", ".join(types) # Show ALL types
        
        print(f"{reviews:<10} {rating:<8} {name}")
        print(f"           Type: {primary_type} | Tags: {types_str}")
        if summary:
            print(f"           Summary: {summary}")
        print("-" * 60)

    # 5. Generate Map
    generate_map_html(api_key, lat, lng, sorted_places, radius_meters)

if __name__ == "__main__":
    main()
