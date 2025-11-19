import webbrowser
import requests
import difflib
from urllib.parse import quote_plus
import concurrent.futures

# ---------------------------------------------------------
#  MANUAL WEBSITE MAP (instant opening, no checking needed)
# ---------------------------------------------------------
CUSTOM_SITES = {
    # Social Media
    "google": "google.com",
    "youtube": "youtube.com",
    "facebook": "facebook.com",
    "instagram": "instagram.com",
    "twitter": "twitter.com",
    "x": "twitter.com",
    "snapchat": "snapchat.com",
    "reddit": "reddit.com",
    "discord": "discord.com",
    "whatsapp": "web.whatsapp.com",
    "telegram": "web.telegram.org",

    # Indian E-Commerce
    "amazon": "amazon.in",
    "flipkart": "flipkart.com",
    "myntra": "myntra.com",
    "ajio": "ajio.com",
    "meesho": "meesho.com",
    "tatacliq": "tatacliq.com",
    "snapdeal": "snapdeal.com",

    # Govt / Services
    "indian railway": "indianrail.gov.in",
    "railway": "indianrail.gov.in",
    "aadhar": "myaadhaar.uidai.gov.in",
    "uidai": "myaadhaar.uidai.gov.in",
    "epfo": "epfindia.gov.in",
    "cbse": "cbse.gov.in",

    # Universities
    "igntu": "igntu.ac.in",
    "ignou": "ignou.ac.in",
    "bhu": "bhu.ac.in",
    "delhi university": "du.ac.in",
    "du": "du.ac.in",
    "jnu": "jnu.ac.in",
    "amity": "amity.edu",
    "anna university": "annauniv.edu",
    "pune university": "unipune.ac.in",

    # Others
    "github": "github.com",
    "stack overflow": "stackoverflow.com",
}

CUSTOM_SITES = {k.lower(): v for k, v in CUSTOM_SITES.items()}

# ---------------------------------------------------------
#  FAST MANUAL SITE OPENING
# ---------------------------------------------------------
def try_manual_site_open(phrase, speak=None):
    """
    Try to open a manual mapped site.
    If speak is provided, it will speak the name.
    Returns True if site was opened.
    """
    p = phrase.lower().strip()

    # direct substring match
    for key, dom in CUSTOM_SITES.items():
        if key in p:
            if speak:
                speak(f"Opening {key}")
            webbrowser.open("https://" + dom)
            return True

    # fuzzy match
    keys = list(CUSTOM_SITES.keys())
    match = difflib.get_close_matches(p, keys, n=1, cutoff=0.6)
    if match:
        dom = CUSTOM_SITES[match[0]]
        if speak:
            speak(f"Opening {match[0]}")
        webbrowser.open("https://" + dom)
        return True

    # last-word match
    last = p.split()[-1]
    if last in CUSTOM_SITES:
        dom = CUSTOM_SITES[last]
        if speak:
            speak(f"Opening {last}")
        webbrowser.open("https://" + dom)
        return True

    return False

# ---------------------------------------------------------
#  FAST DOMAIN CHECK
# ---------------------------------------------------------
FAST_CHECK_TIMEOUT = 0.8
PARALLEL_WAIT = 0.9

def is_domain_alive_quick(domain, timeout=FAST_CHECK_TIMEOUT):
    """ Quick check for domain reachability. """
    try:
        url = domain if domain.startswith("http") else "https://" + domain
        try:
            r = requests.head(url, allow_redirects=True, timeout=timeout)
            if 200 <= r.status_code < 400:
                return True
        except Exception:
            r = requests.get(url, allow_redirects=True, timeout=timeout, stream=True)
            if 200 <= r.status_code < 400:
                return True
    except:
        pass
    return False

# ---------------------------------------------------------
#  SMART WEBSITE OPENER (fallback)
# ---------------------------------------------------------
def smart_open_website(spoken_phrase, speak=None):
    """
    Fast, parallel domain checking fallback.
    """
    phrase = spoken_phrase.lower().strip()

    # Clean filler words
    for w in ["website", "site", "official", "page", "the"]:
        phrase = phrase.replace(" " + w + " ", " ")
        phrase = phrase.replace(w + " ", "")
        phrase = phrase.replace(" " + w, "")
    phrase = phrase.strip()

    if not phrase:
        if speak: speak("Please say a website name.")
        return

    # if user directly says instagram.com
    if "." in phrase:
        domain = phrase.replace(" ", "")
        if is_domain_alive_quick(domain):
            if speak: speak(f"Opening {domain}")
            webbrowser.open("https://" + domain)
            return

    compact = phrase.replace(" ", "")
    hyphen = phrase.replace(" ", "-")

    prioritized_tlds = [".com", ".in", ".co.in", ".ac.in", ".org", ".net", ".io", ".app"]

    # Build candidate list
    candidates = []
    for tld in prioritized_tlds:
        candidates.append(compact + tld)
        candidates.append("www." + compact + tld)
    for tld in prioritized_tlds:
        candidates.append(hyphen + tld)
        candidates.append("www." + hyphen + tld)

    # Remove duplicates
    final = []
    seen = set()
    for c in candidates:
        if c not in seen:
            seen.add(c)
            final.append(c)

    # Parallel check
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(final))) as exe:
        future_map = {exe.submit(is_domain_alive_quick, dom): dom for dom in final}
        try:
            for fut in concurrent.futures.as_completed(future_map, timeout=PARALLEL_WAIT):
                dom = future_map[fut]
                try:
                    if fut.result():
                        if speak: speak(f"Opening {dom.replace('www.', '')}")
                        webbrowser.open("https://" + dom)
                        return
                except:
                    pass
        except concurrent.futures.TimeoutError:
            pass

    # fallback: open .com
    fallback = compact + ".com"
    if speak: speak(f"Opening {compact}")
    webbrowser.open("https://" + fallback)
