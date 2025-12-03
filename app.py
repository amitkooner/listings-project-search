#!/usr/bin/env python3
"""
Listings Project Search Interface v2
=====================================
A Streamlit web app with improved scraping and filtering.

Run with: streamlit run app.py
"""

import streamlit as st
import requests
from bs4 import BeautifulSoup
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional
import re
from urllib.parse import urljoin
import json

# Page config
st.set_page_config(
    page_title="Listings Project Search",
    page_icon="🏠",
    layout="wide"
)

# ============================================================
# DATA MODELS
# ============================================================

@dataclass
class Listing:
    title: str
    price: Optional[float]
    price_period: str
    neighborhood: str
    borough_or_area: str
    city: str
    listing_type: str
    start_date: Optional[datetime]
    end_date: Optional[datetime]
    description: str
    url: str
    sqft: Optional[int] = None
    pet_friendly: bool = False
    featured: bool = False
    
    def monthly_price(self) -> Optional[float]:
        if not self.price:
            return None
        if self.price_period == "month":
            return self.price
        elif self.price_period == "week":
            return self.price * 4.33
        elif self.price_period == "day":
            return self.price * 30
        return self.price
    
    def daily_price(self) -> Optional[float]:
        if not self.price:
            return None
        if self.price_period == "day":
            return self.price
        elif self.price_period == "week":
            return self.price / 7
        elif self.price_period == "month":
            return self.price / 30
        return self.price / 30
    
    def total_price(self) -> Optional[float]:
        if not self.price or not self.start_date:
            return None
        
        if self.end_date:
            days = (self.end_date - self.start_date).days
            if days <= 0:
                days = 30
        else:
            days = 30
        
        daily = self.daily_price()
        if daily:
            return daily * days
        return None
    
    def duration_days(self) -> Optional[int]:
        if self.start_date and self.end_date:
            return (self.end_date - self.start_date).days
        return None
    
    def matches_date_range(self, target_start: datetime, target_end: datetime, 
                           start_tolerance: int = 3, end_tolerance: int = 3) -> tuple[bool, str]:
        """
        Check if listing dates are close to target dates.
        Returns (matches, reason) tuple.
        """
        if not self.start_date:
            return True, "No dates specified"
        
        reasons = []
        
        # Check if listing START is within target start ± tolerance
        start_min = target_start - timedelta(days=start_tolerance)
        start_max = target_start + timedelta(days=start_tolerance)
        start_ok = start_min <= self.start_date <= start_max
        
        if not start_ok:
            diff = (self.start_date - target_start).days
            if diff < 0:
                reasons.append(f"Starts {abs(diff)} days too early")
            else:
                reasons.append(f"Starts {diff} days too late")
        
        # Check if listing END is within target end ± tolerance (if listing has end date)
        end_ok = True
        if self.end_date:
            end_min = target_end - timedelta(days=end_tolerance)
            end_max = target_end + timedelta(days=end_tolerance)
            end_ok = end_min <= self.end_date <= end_max
            
            if not end_ok:
                diff = (self.end_date - target_end).days
                if diff < 0:
                    reasons.append(f"Ends {abs(diff)} days too early")
                else:
                    reasons.append(f"Ends {diff} days too late")
        
        matches = start_ok and end_ok
        reason = "; ".join(reasons) if reasons else "Dates match"
        
        return matches, reason


# ============================================================
# CITY & NEIGHBORHOOD DATA
# ============================================================

CITIES = {
    "New York City": "new-york-city",
    "Hudson Valley / Upstate NY": "hudson-valley-upstate-ny",
    "Long Island": "long-island",
    "Westchester": "westchester",
    "New Jersey": "new-jersey",
    "Connecticut": "connecticut",
    "Los Angeles Area": "los-angeles-area",
    "San Francisco Bay Area": "san-francisco-bay-area",
    "Chicago": "chicago",
    "Boston / Massachusetts": "massachusetts",
    "Washington DC Area": "dc-area",
    "Philadelphia": "philadelphia",
    "Seattle": "seattle",
    "Portland, OR": "portland",
    "Austin / Texas": "texas",
    "Denver / Colorado": "colorado",
    "Miami": "miami",
    "Nashville": "nashville",
    "New Orleans": "new-orleans",
    "Raleigh": "raleigh",
    "Rhode Island": "rhode-island",
    "London": "london",
    "Berlin": "berlin",
    "Paris": "paris",
    "Amsterdam": "amsterdam",
    "Barcelona": "barcelona",
    "Lisbon": "lisbon",
    "Greece": "greece",
    "Mexico City": "mexico-city",
}

NEIGHBORHOODS = {
    "new-york-city": {
        "Brooklyn": [
            "Greenpoint", "Williamsburg", "Bushwick", "Bed-Stuy", "Bedford-Stuyvesant",
            "Crown Heights", "Prospect Heights", "Park Slope", "Fort Greene", 
            "Clinton Hill", "DUMBO", "Brooklyn Heights", "Cobble Hill", 
            "Carroll Gardens", "Boerum Hill", "Gowanus", "Red Hook",
            "Windsor Terrace", "Prospect Lefferts Gardens", "Flatbush",
            "Sunset Park", "Bay Ridge", "Ridgewood", "Kensington"
        ],
        "Manhattan": [
            "Upper West Side", "Upper East Side", "Harlem", "East Harlem",
            "Washington Heights", "Inwood", "Morningside Heights", "Hamilton Heights",
            "Hell's Kitchen", "Midtown", "Chelsea", "Flatiron", "Gramercy",
            "East Village", "West Village", "Greenwich Village", "SoHo",
            "NoHo", "Tribeca", "Lower East Side", "Chinatown", "Financial District",
            "Murray Hill", "Kips Bay", "NoMad", "Two Bridges", "Lenox Hill"
        ],
        "Queens": [
            "Astoria", "Long Island City", "Sunnyside", "Woodside", 
            "Jackson Heights", "Flushing", "Forest Hills", "Ridgewood"
        ],
        "Bronx": ["South Bronx", "Riverdale", "Fordham", "Pelham Bay"],
    },
    "hudson-valley-upstate-ny": {
        "Hudson Valley": [
            "Hudson", "Kingston", "Beacon", "Cold Spring", "Rhinebeck",
            "Woodstock", "Saugerties", "New Paltz", "Catskill", "Tivoli",
            "Red Hook", "Millbrook", "Poughkeepsie", "Newburgh"
        ],
        "Catskills": [
            "Phoenicia", "Big Indian", "Fleischmanns", "Margaretville",
            "Andes", "Delhi", "Roxbury", "Hunter", "Tannersville"
        ],
    },
    "los-angeles-area": {
        "Central LA": [
            "Silver Lake", "Echo Park", "Los Feliz", "Hollywood", 
            "East Hollywood", "Koreatown", "Mid-Wilshire", "Hancock Park"
        ],
        "Westside": [
            "Venice", "Santa Monica", "Mar Vista", "Culver City",
            "West LA", "Westwood", "Brentwood", "Pacific Palisades"
        ],
        "East LA": [
            "Highland Park", "Eagle Rock", "Glassell Park", "Atwater Village",
            "Frogtown", "Lincoln Heights", "Boyle Heights"
        ],
    },
    "san-francisco-bay-area": {
        "San Francisco": [
            "Mission", "Castro", "Noe Valley", "Hayes Valley", "SOMA",
            "Marina", "Pacific Heights", "Nob Hill", "Russian Hill",
            "North Beach", "Haight-Ashbury", "Cole Valley", "Inner Sunset",
            "Outer Sunset", "Richmond", "Potrero Hill", "Dogpatch"
        ],
        "East Bay": ["Oakland", "Berkeley", "Emeryville", "Alameda"],
    },
}

LISTING_TYPES = {
    "All Types": "all",
    "Sublets Only": "sublets",
    "Full Rentals": "rentals", 
    "Rooms": "rooms",
}


# ============================================================
# IMPROVED SCRAPER
# ============================================================

def parse_price(text: str) -> tuple[Optional[float], str]:
    """Extract price and period from text"""
    # Look for patterns like $2,400/month, $125/day, $850/week
    patterns = [
        (r'\$(\d{1,3}(?:,\d{3})*)/day', 'day'),
        (r'\$(\d{1,3}(?:,\d{3})*)/week', 'week'),
        (r'\$(\d{1,3}(?:,\d{3})*)/month', 'month'),
        (r'\$(\d{1,3}(?:,\d{3})*)/mo', 'month'),
        (r'\$(\d{1,3}(?:,\d{3})*)(?:\s|$|·)', 'month'),  # Default to month
    ]
    
    for pattern, period in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            price = float(match.group(1).replace(',', ''))
            return price, period
    
    return None, 'month'


def parse_dates(text: str) -> tuple[Optional[datetime], Optional[datetime]]:
    """Extract date range from text"""
    # Pattern: December 19, 2025 - January 23, 2026
    pattern = r'(\w+\s+\d{1,2},?\s+\d{4})\s*[-–]\s*(\w+\s+\d{1,2},?\s+\d{4})'
    match = re.search(pattern, text)
    
    if match:
        start_str, end_str = match.groups()
        
        for fmt in ['%B %d, %Y', '%B %d %Y', '%b %d, %Y', '%b %d %Y']:
            try:
                start_date = datetime.strptime(start_str.replace(',', ''), fmt.replace(',', ''))
                end_date = datetime.strptime(end_str.replace(',', ''), fmt.replace(',', ''))
                return start_date, end_date
            except ValueError:
                continue
    
    # Try single date
    single_pattern = r'(\w+\s+\d{1,2},?\s+\d{4})'
    match = re.search(single_pattern, text)
    if match:
        for fmt in ['%B %d, %Y', '%B %d %Y']:
            try:
                start_date = datetime.strptime(match.group(1).replace(',', ''), fmt.replace(',', ''))
                return start_date, None
            except ValueError:
                continue
    
    return None, None


def parse_location(text: str) -> tuple[str, str]:
    """Extract neighborhood and borough from text"""
    # Pattern: Bushwick, Brooklyn or Carroll Gardens, Brooklyn
    # Also handles: Bedford-Stuyvesant, BROOKLYN or Lenox Hill/UES, Manhattan
    pattern = r'([A-Za-z\s\-/]+?),\s*(Brooklyn|Manhattan|Queens|Bronx|Staten Island|New York|NY|Los Angeles|San Francisco|[A-Za-z\s]+?)(?:\s*[·|]|\s*$)'
    
    match = re.search(pattern, text)
    if match:
        neighborhood = match.group(1).strip()
        borough = match.group(2).strip()
        # Clean up neighborhood (remove trailing dates/prices)
        neighborhood = re.sub(r'\d{4}.*', '', neighborhood).strip()
        return neighborhood, borough
    
    return "", ""


def parse_sqft(text: str) -> Optional[int]:
    """Extract square footage"""
    match = re.search(r'(\d{3,4})\s*sq\.?\s*ft', text, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None


@st.cache_data(ttl=1800, show_spinner=False)  # Cache for 30 minutes
def scrape_listings(city_slug: str, listing_type: str = "all") -> list[Listing]:
    """Scrape listings using requests + BeautifulSoup"""
    
    base_url = "https://www.listingsproject.com"
    type_suffix = "" if listing_type == "all" else f"/{listing_type}"
    url = f"{base_url}/real-estate/{city_slug}{type_suffix}"
    
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    })
    
    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        st.error(f"Error fetching listings: {e}")
        return []
    
    soup = BeautifulSoup(response.text, 'html.parser')
    listings = []
    seen_urls = set()
    
    # Find all listing links and their parent containers
    listing_links = soup.find_all('a', href=re.compile(r'/listings/'))
    
    for link in listing_links:
        href = link.get('href', '')
        if not href or href in seen_urls:
            continue
        
        full_url = urljoin(base_url, href)
        if full_url in seen_urls:
            continue
        seen_urls.add(full_url)
        
        # Get the parent container with all the listing info
        # Walk up to find a meaningful parent
        parent = link
        for _ in range(5):  # Go up to 5 levels
            if parent.parent:
                parent = parent.parent
                parent_text = parent.get_text(separator=' ', strip=True)
                # Stop if we have enough content (price and date patterns)
                if '$' in parent_text and ('2025' in parent_text or '2026' in parent_text):
                    break
        
        text = parent.get_text(separator=' ', strip=True)
        
        # Parse all the data
        price, price_period = parse_price(text)
        start_date, end_date = parse_dates(text)
        neighborhood, borough = parse_location(text)
        sqft = parse_sqft(text)
        
        # Get title from link text or nearby heading
        title = link.get_text(strip=True)
        if not title or len(title) < 5:
            # Try to find a better title
            title_elem = parent.find(['h2', 'h3', 'h4', 'strong'])
            if title_elem:
                title = title_elem.get_text(strip=True)
        title = title[:100] if title else "Listing"
        
        # Determine listing type
        text_lower = text.lower()
        if "lease takeover" in text_lower:
            l_type = "lease_takeover"
        elif "sublet" in text_lower:
            l_type = "sublet"
        elif "room" in text_lower and ("roommate" in text_lower or "rooms for" in text_lower):
            l_type = "room"
        else:
            l_type = "rent"
        
        # Check pet friendly
        pet_friendly = any(x in text_lower for x in ["pet friendly", "pets allowed", "pet-friendly", "pets ok", "pets welcome"])
        
        # Check featured
        featured = "featured" in text_lower
        
        listing = Listing(
            title=title,
            price=price,
            price_period=price_period,
            neighborhood=neighborhood,
            borough_or_area=borough,
            city=city_slug,
            listing_type=l_type,
            start_date=start_date,
            end_date=end_date,
            description=text[:500],
            url=full_url,
            sqft=sqft,
            pet_friendly=pet_friendly,
            featured=featured
        )
        listings.append(listing)
    
    return listings


# ============================================================
# LISTING CARD RENDERER
# ============================================================

def render_listing_card(l: Listing, reasons: list[str], is_matched: bool, debug_mode: bool):
    """Render a single listing card with optional strikethrough for unmatched"""
    
    with st.container():
        # Use different styling for unmatched
        if not is_matched:
            st.markdown(
                """<style>
                .unmatched-listing { opacity: 0.6; }
                </style>""", 
                unsafe_allow_html=True
            )
        
        col1, col2, col3, col4, col5 = st.columns([2.5, 1, 1, 1, 1.5])
        
        with col1:
            location_str = l.neighborhood if l.neighborhood else "Unknown"
            if l.borough_or_area:
                location_str += f", {l.borough_or_area}"
            
            if is_matched:
                st.markdown(f"**{location_str}**")
            else:
                st.markdown(f"~~**{location_str}**~~")
                # Show why it was excluded
                for reason in reasons:
                    st.caption(f"⚠️ {reason}")
            
            type_emoji = {"sublet": "🔄", "rent": "🏠", "lease_takeover": "📝", "room": "🚪"}
            type_label = l.listing_type.replace("_", " ").title()
            st.caption(f"{type_emoji.get(l.listing_type, '🏠')} {type_label}")
            
            if l.sqft:
                st.caption(f"📐 {l.sqft} sq ft")
        
        with col2:
            if l.daily_price():
                st.metric("$/Day", f"${l.daily_price():,.0f}")
            else:
                st.metric("$/Day", "—")
        
        with col3:
            if l.monthly_price():
                st.metric("$/Month", f"${l.monthly_price():,.0f}")
            else:
                st.metric("$/Month", "—")
        
        with col4:
            if l.total_price():
                st.metric("Total", f"${l.total_price():,.0f}")
            else:
                st.metric("Total", "—")
        
        with col5:
            if l.start_date:
                date_str = l.start_date.strftime("%b %d")
                if l.end_date:
                    date_str += f" → {l.end_date.strftime('%b %d')}"
                st.caption(f"📅 {date_str}")
            
            if l.duration_days():
                st.caption(f"⏱️ {l.duration_days()} days")
            
            badges = []
            if l.pet_friendly:
                badges.append("🐾")
            if l.featured:
                badges.append("⭐")
            if badges:
                st.caption(" ".join(badges))
            
            st.link_button("View →", l.url, use_container_width=True)
        
        # Debug info
        if debug_mode:
            with st.expander("🔧 Debug info"):
                st.code(f"""Price: {l.price} / {l.price_period}
Neighborhood: {l.neighborhood}
Borough: {l.borough_or_area}
Start: {l.start_date}
End: {l.end_date}
Type: {l.listing_type}
Pet: {l.pet_friendly}
Title: {l.title[:50]}...
Raw text preview: {l.description[:200]}...""")
        
        st.divider()


# ============================================================
# UI
# ============================================================

def main():
    st.title("🏠 Listings Project Search")
    st.markdown("*Search and compare listings with price breakdowns. New listings every Wednesday!*")
    
    # Sidebar for search criteria
    with st.sidebar:
        st.header("🔍 Search Criteria")
        
        # City selection
        city_name = st.selectbox(
            "City / Region",
            options=list(CITIES.keys()),
            index=0
        )
        city_slug = CITIES[city_name]
        
        # Listing type
        listing_type_name = st.selectbox(
            "Listing Type",
            options=list(LISTING_TYPES.keys()),
            index=0
        )
        listing_type = LISTING_TYPES[listing_type_name]
        
        st.divider()
        
        # Neighborhood selection
        st.subheader("📍 Neighborhoods")
        
        city_neighborhoods = NEIGHBORHOODS.get(city_slug, {})
        
        if city_neighborhoods:
            selected_areas = st.multiselect(
                "Select Areas/Boroughs",
                options=list(city_neighborhoods.keys()),
                default=[]
            )
            
            available_neighborhoods = []
            for area in selected_areas:
                available_neighborhoods.extend(city_neighborhoods.get(area, []))
            
            if available_neighborhoods:
                selected_neighborhoods = st.multiselect(
                    "Select Neighborhoods",
                    options=sorted(available_neighborhoods),
                    default=[]
                )
            else:
                selected_neighborhoods = []
                if selected_areas:
                    st.info("Select areas above to see neighborhoods")
        else:
            selected_neighborhoods = []
        
        # Custom neighborhood input
        custom_neighborhoods = st.text_input(
            "Additional neighborhoods (comma-separated)",
            help="Add any neighborhoods not in the list"
        )
        if custom_neighborhoods:
            selected_neighborhoods = list(selected_neighborhoods) + [n.strip() for n in custom_neighborhoods.split(',')]
        
        st.divider()
        
        # Date range
        st.subheader("📅 Date Range")
        
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input(
                "Start Date",
                value=datetime.now().date() + timedelta(days=7),
                min_value=datetime.now().date()
            )
        with col2:
            end_date = st.date_input(
                "End Date",
                value=datetime.now().date() + timedelta(days=90),
                min_value=start_date
            )
        
        # Separate date tolerance sliders
        st.markdown("**Date Flexibility**")
        col1, col2 = st.columns(2)
        with col1:
            start_tolerance = st.slider(
                "Start ± days",
                min_value=0,
                max_value=14,
                value=3,
                help="Include listings starting within this many days"
            )
        with col2:
            end_tolerance = st.slider(
                "End ± days",
                min_value=0,
                max_value=14,
                value=3,
                help="Include listings ending within this many days"
            )
        
        st.divider()
        
        # Price filters
        st.subheader("💰 Price Range")
        
        col1, col2 = st.columns(2)
        with col1:
            min_price = st.number_input(
                "Min ($/month)",
                min_value=0,
                max_value=20000,
                value=0,
                step=100
            )
        with col2:
            max_price = st.number_input(
                "Max ($/month)",
                min_value=0,
                max_value=20000,
                value=5000,
                step=100
            )
        
        # Pet friendly filter
        pet_friendly_only = st.checkbox("🐾 Pet-friendly only")
        
        st.divider()
        
        # Search button
        search_clicked = st.button("🔍 Search Listings", type="primary", use_container_width=True)
        
        # Clear cache button
        if st.button("🔄 Refresh Data", use_container_width=True):
            st.cache_data.clear()
            st.success("Cache cleared! Click Search to fetch fresh data.")
        
        # Debug mode
        debug_mode = st.checkbox("🔧 Debug mode", help="Show raw parsing data")
    
    # Main content area
    if search_clicked or 'listings' in st.session_state:
        if search_clicked:
            with st.spinner("Fetching listings from Listings Project..."):
                listings = scrape_listings(city_slug, listing_type)
                st.session_state['listings'] = listings
                st.session_state['search_params'] = {
                    'city': city_name,
                    'neighborhoods': selected_neighborhoods,
                    'start_date': start_date,
                    'end_date': end_date,
                    'start_tolerance': start_tolerance,
                    'end_tolerance': end_tolerance,
                    'min_price': min_price,
                    'max_price': max_price,
                    'pet_friendly': pet_friendly_only,
                    'debug_mode': debug_mode
                }
        
        listings = st.session_state.get('listings', [])
        params = st.session_state.get('search_params', {})
        debug_mode = params.get('debug_mode', False)
        
        if not listings:
            st.warning("No listings found. Try a different city or check back on Wednesday when new listings are posted!")
            st.info("💡 Tip: Make sure you're connected to the internet and the site is accessible.")
            return
        
        # Filter listings and track match status
        matched = []
        unmatched = []
        
        for l in listings:
            mismatch_reasons = []
            
            # Neighborhood filter (case-insensitive partial match)
            neighborhood_ok = True
            if params.get('neighborhoods'):
                neighborhoods_lower = [n.lower() for n in params['neighborhoods']]
                listing_location = (l.neighborhood + " " + l.borough_or_area).lower()
                if not any(n in listing_location for n in neighborhoods_lower):
                    neighborhood_ok = False
                    mismatch_reasons.append(f"Neighborhood: {l.neighborhood or 'Unknown'}")
            
            # Date filter with separate tolerances
            date_ok = True
            date_reason = ""
            if params.get('start_date') and params.get('end_date'):
                start_dt = datetime.combine(params['start_date'], datetime.min.time())
                end_dt = datetime.combine(params['end_date'], datetime.min.time())
                date_ok, date_reason = l.matches_date_range(
                    start_dt, end_dt, 
                    params.get('start_tolerance', 3),
                    params.get('end_tolerance', 3)
                )
                if not date_ok:
                    mismatch_reasons.append(f"Dates: {date_reason}")
            
            # Price filter
            price_ok = True
            monthly = l.monthly_price()
            if monthly:
                if params.get('min_price', 0) > 0 and monthly < params['min_price']:
                    price_ok = False
                    mismatch_reasons.append(f"Price too low: ${monthly:,.0f}/mo")
                if params.get('max_price', 0) > 0 and monthly > params['max_price']:
                    price_ok = False
                    mismatch_reasons.append(f"Price too high: ${monthly:,.0f}/mo")
            
            # Pet friendly filter
            pet_ok = True
            if params.get('pet_friendly') and not l.pet_friendly:
                pet_ok = False
                mismatch_reasons.append("Not pet-friendly")
            
            # Categorize
            if neighborhood_ok and date_ok and price_ok and pet_ok:
                matched.append((l, []))
            else:
                unmatched.append((l, mismatch_reasons))
        
        filtered = matched  # For backward compatibility
        
        # Display results
        st.subheader(f"📋 Results: {len(matched)} listings match your criteria")
        st.caption(f"Scraped {len(listings)} total · {len(matched)} matching · {len(unmatched)} excluded")
        
        if not matched and not unmatched:
            st.info("No listings found. Try a different city or check back on Wednesday.")
            return
        
        # Sorting options
        col1, col2 = st.columns([2, 1])
        with col1:
            sort_by = st.selectbox(
                "Sort by",
                options=["Price/Day (Low→High)", "Price/Day (High→Low)", 
                        "Price/Month (Low→High)", "Price/Month (High→Low)",
                        "Start Date", "Duration (Longest first)"],
                index=0
            )
        
        # Sort function
        def sort_key(item):
            l = item[0] if isinstance(item, tuple) else item
            if "Day (Low" in sort_by:
                return l.daily_price() or float('inf')
            elif "Day (High" in sort_by:
                return -(l.daily_price() or 0)
            elif "Month (Low" in sort_by:
                return l.monthly_price() or float('inf')
            elif "Month (High" in sort_by:
                return -(l.monthly_price() or 0)
            elif "Duration" in sort_by:
                return -(l.duration_days() or 0)
            else:  # Start Date
                return l.start_date or datetime.max
        
        matched.sort(key=sort_key)
        unmatched.sort(key=sort_key)
        
        # Summary stats (only from matched)
        matched_listings = [item[0] for item in matched]
        valid_daily = [l.daily_price() for l in matched_listings if l.daily_price()]
        valid_monthly = [l.monthly_price() for l in matched_listings if l.monthly_price()]
        
        if valid_daily:
            st.divider()
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Lowest $/Day", f"${min(valid_daily):,.0f}")
            with col2:
                st.metric("Avg $/Day", f"${sum(valid_daily)/len(valid_daily):,.0f}")
            with col3:
                st.metric("Lowest $/Month", f"${min(valid_monthly):,.0f}" if valid_monthly else "—")
            with col4:
                st.metric("Avg $/Month", f"${sum(valid_monthly)/len(valid_monthly):,.0f}" if valid_monthly else "—")
        
        st.divider()
        
        # Display MATCHED listings
        if matched:
            st.markdown("### ✅ Matching Listings")
            for l, reasons in matched[:30]:
                render_listing_card(l, reasons, is_matched=True, debug_mode=debug_mode)
        
        # Display UNMATCHED listings
        if unmatched:
            st.markdown("### ❌ Excluded Listings")
            st.caption("These listings don't match your criteria but are shown for reference")
            for l, reasons in unmatched:
                render_listing_card(l, reasons, is_matched=False, debug_mode=debug_mode)
    
    else:
        # Initial state
        st.info("👈 Configure your search criteria in the sidebar and click **Search Listings**")
        
        st.markdown("""
        ### How to Use
        
        1. **Select your city/region** - Now includes Hudson Valley, Westchester, and more!
        2. **Choose neighborhoods** you're interested in (or leave empty for all)
        3. **Set your date range** - when you need the place
        4. **Adjust date flexibility separately** for start and end dates
        5. **Set your budget** - filter by monthly price
        6. Click **Search Listings**!
        
        ### Price Breakdown
        
        Results show:
        - **$/Day**: Daily rate for easy comparison across different listing durations
        - **$/Month**: Monthly rate (calculated from daily/weekly if needed)
        - **Total**: Estimated total cost for the full listing duration
        
        ---
        
        *💡 Tip: Listings Project updates every **Wednesday morning** with new listings!*
        """)


if __name__ == "__main__":
    main()
