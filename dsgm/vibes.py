"""The Astro Bot DS soundtrack brief (the user's document), track by track, as vibe tags; and how a rendered DS
track's measured features score against each tag.

Vibe vocabulary
  style:  electronic techno dance pop rock metal jazz latin reggaeton funk orchestral march country western
          hawaiian arabic japanese native ethnic shanty 8bit vaporwave cartoon carnival
  mood:   fun cool chill heartfelt epic aggressive creepy spooky tense quirky dramatic adventurous
  tempo:  slow fast
  timbre: guitar bass acoustic synth whistle harmonica jawharp percussion
  place:  winter underwater cave desert beach space funfair"""

TRACKS = [
    ("I Am ASTRO BOT (ASTRO BOT DS Mix)", "Robotic and synthetic techno anthem that is full of fun and adventure",
     "electronic techno synth fun adventurous epic"),
    ("The Satelite", "A random but kind of comprehensible set of acoustic basses and guitars, random sounds and a synth.",
     "acoustic bass guitar synth quirky"),
    ("Astro", "A nice and cool jam, used in Sky Garden", "cool funk chill fun"),
    ("Crash Site", "Guitars and jaw harps, then a western with whistle and a little techno beat (kind of epic).",
     "guitar jawharp western whistle electronic epic"),
    ("Cooling Springs", "A nice and slow electronic reggaeton beat, used in that one snow level.",
     "electronic reggaeton latin slow winter"),
    ("Disco Tree", "A great guitar and bass latin electronic dance beat.", "guitar bass latin electronic dance"),
    ("Disco Tree (Miniboss Mix)", "The same as Disco Tree but more electronic", "electronic dance latin aggressive"),
    ("12-Bar BOT (Funfair Mix)", "A fun electronic track", "electronic fun funfair"),
    ("Bite It (Gorila Boss) and all other boss tracks", "An edgy metal rock track.", "metal rock aggressive guitar"),
    ("Spike Bot", "A latin drum mix then a fun cool track.", "latin percussion fun cool"),
    ("Specter", "A very fast-paced electronic.", "electronic techno fast"),
    ("Follow Me (Into the Storm)", "A very amazing electronic pop track", "electronic pop fun"),
    ("Push The Boat Out (Beach Remix)", "A fast paced rock track then a nice cool harmonica track.",
     "rock fast harmonica cool beach"),
    ("Big Wave", "A very great sounding rock track.", "rock guitar"),
    ("Tan Tradicional", "A latin/pop fusion track.", "latin pop fun"),
    ("Tite Mites", "A creepy but cool track.", "creepy cool"),
    ("Sad Seed", "A nice, slow cool track", "slow cool chill"),
    ("Papa Tree", "A great dance track.", "dance electronic fun"),
    ("You Know What You've Got To Do", "A troublesome track.", "tense dramatic"),
    ("Quel Fromage", "A kind of track that you would hear in an old cartoon.", "cartoon quirky fun"),
    ("Twinkle Toes", "A creepy and spooky track", "creepy spooky"),
    ("Retro Rampage (Speedy Remix)", "A fast-paced 8-bit track", "8bit fast fun"),
    ("Casino (No Guarantino)", "A very jazzy latin track", "jazz latin"),
    ("Trapped in Time", "A very Arabic/deserty track", "arabic desert"),
    ("Rattled", "Same as Tite Mites, but with more Arabic instruments", "creepy cool arabic"),
    ("Botbi Beach (Broken Remix)", "A nice slow Hawaiian song with electronic bits.", "hawaiian slow electronic beach"),
    ("Botbi Beach", "A nice Hawaiian song.", "hawaiian beach acoustic"),
    ("Ninja Bots Konnichiwa", "A Japanese-esque track with electronic tones.", "japanese electronic"),
    ("Ninja Bots", "The same but much faster.", "japanese electronic fast"),
    ("Hissy Fit", "More Arabic", "arabic cave"),
    ("What Was That?", "Same as the last 2 cave tracks but spooky.", "arabic cave spooky"),
    ("I Haven't Thought That Far Ahead", "A dramatic electronic track.", "electronic dramatic"),
    ("Decidedly Spooky (Miniboss Mix)", "Fast and spooky.", "spooky fast aggressive"),
    ("Broken Bridge", "A good sounding native instrument track.", "native ethnic percussion"),
    ("Pit of Peril", "A very jazzy track.", "jazz"),
    ("Muteki Forest", "Same as Pit of Peril.", "jazz"),
    ("Marine Serine", "A slow, and kind of unnerving underwater track.", "underwater slow creepy"),
    ("Push That Boat Out", "A very great sea shanty.", "shanty fun"),
    ("Decided Spooky", "A kinda creepy track.", "creepy spooky"),
    ("Frightfully Fun", "Spooky!! And fun!", "spooky fun"),
    ("Ninja Bots (Remix)", "A more aggressive version of Ninja Bots.", "japanese electronic aggressive fast"),
    ("Ninja Bots Sayonara", "Same Japanese Electronic.", "japanese electronic"),
    ("Windswept", "Arabic Rock!", "arabic rock"),
    ("Windswept (Miniboss Mix)", "Same as Windswept but more aggressive.", "arabic rock aggressive"),
    ("Trapped in Time (Acoustic Mix)", "Trapped in Time but with acoustic instruments.", "arabic acoustic desert"),
    ("Cooling Springs (Chill Remix)", "Same but a lot more wintery.", "winter chill slow"),
    ("Freeze Your BOT Off", "Wintery and bossy.", "winter aggressive"),
    ("You Can't Catch Me (SSD Remix)", "Sounds like vaporwave or 80's pop.", "vaporwave pop synth"),
    ("Luna", "A song you'll hear in a sideshow.", "carnival quirky"),
    ("Sola", "Basically a B-side to Luna", "carnival quirky"),
    ("A Fire In Your Mind", "The most epic Mythic Rock!", "rock epic"),
    ("Firebooter", "Panic! Pirates!!", "shanty fast tense"),
    ("Hatch a Plan (Bird Boss)", "Orchestral and rock.", "orchestral rock aggressive"),
    ("Every Dusk & Dawn", "A short but very cool track", "cool chill"),
    ("Strength to Stand Alone", "A very nice ethnic track.", "ethnic"),
    ("Restore Power", "A pretty intense moving track.", "tense dramatic fast"),
    ("Takedown", "A very epic track", "epic dramatic"),
    ("Big Wave (Trash Remix)", "A very edgy spin on Big Wave.", "rock aggressive"),
    ("You Can't Catch Me (SSD Powerup & Boss Remix)", "A cooler version of YCCM", "vaporwave synth cool aggressive"),
    ("Crash Site (Dark Mix)", "A chiller version of Crash Site", "western chill electronic"),
    ("The Launch", "An orchestral marching song!", "orchestral march"),
    ("Come on Then (Nebulax's Song)", "The coolest of the boss tracks", "aggressive cool electronic rock"),
    ("Surprise!!", "An orchestral shock track.", "orchestral dramatic"),
    ("Build a Bot", "A culmination of all of Astro's adventures!! Aww!!", "heartfelt epic orchestral"),
    ("Better Together!", "A quite fast-paced track!", "fast fun"),
    ("Astronomical (ASTRO BOT DS Mix)", "A cool and adventurous electronic track.", "electronic cool adventurous space"),
    ("Fixin'", "A country intro then an epic electronic track", "country electronic epic"),
    ("CPU Plaza", "A very amazing bop.", "pop fun"),
    ("Gatcha", "A tech park song!", "electronic funfair fun"),
    ("Safari Park", "The same as Tan Tradicional", "latin pop fun"),
    ("Changing Room", "A quirky track", "quirky"),
    ("Konamrokect Garage", "A very great track of electronic.", "electronic"),
    ("Serect", "A Tite Mite dance party.", "dance creepy electronic"),
    ("Goal! (ASTRO BOT DS Mix)", "A great jazzy goal bop.", "jazz fun"),
    ("Off the Rails", "An epic chase.", "epic fast tense"),
    ("Perseverance", "An epic bop!!", "epic fun"),
    ("Retro Rampage", "Same as the speedy remix but slower.", "8bit fun"),
    ("That's The Way To Do It", "A really chill track.", "chill"),
    ("Memories of Home", "A pretty heartfelt song.", "heartfelt slow"),
    ("Announce Trailer (Unused DS Remix)", "Very epic and orchestral.", "orchestral epic"),
]

OVERALL = 'fun cool'   # "a fun and cool platformer symphony"

# vibe-tag aliases used by the game priors in knowledge.py
ALIAS = {'breakbeat': 'electronic', 'tropical': 'latin', 'sea': 'shanty', 'pirate': 'shanty', 'gothic': 'creepy',
         'chiptune': '8bit', 'retro': '8bit', 'fm': '8bit', 'oldtimey': 'cartoon', 'accordion': 'cartoon',
         'island': 'beach', 'safari': 'ethnic', 'african': 'ethnic', 'tribal': 'native', 'world': 'ethnic',
         'ninja': 'japanese', 'hiphop': 'dance', 'house': 'dance', 'beat': 'dance', 'techno': 'techno',
         'carnival': 'carnival', 'funfair': 'funfair', 'casino': 'jazz', 'classical': 'orchestral',
         'celtic': 'ethnic', 'folk': 'acoustic', 'train': 'adventurous', 'chase': 'tense', 'heroic': 'epic',
         'minimal': 'electronic', 'space': 'space', 'toy': 'quirky', 'robot': 'electronic', 'cute': 'fun',
         'shanty': 'shanty', 'desert': 'desert', 'spooky': 'spooky', 'creepy': 'creepy', 'synth': 'synth'}


def tags(s):
    out = set()
    for w in s.split():
        out.add(ALIAS.get(w, w))
    return out
