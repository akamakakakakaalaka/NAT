"""What every GM / GS / XG preset and every drum-kit key is supposed to sound like, independent of how it was
recorded: bit depth, sample rate, length, looping or effects change the texture, not the identity.

Each entry gives
  desc   - the sound in words (what a listener expects to hear on any synth),
  tags   - the instrument identities that satisfy it, best first (the vocabulary of sample labels, labels.py),
  reg    - the register it is normally played in (lo / mid / hi, or a (low, high) MIDI range),
  art    - articulation: 'sustain' (held at level), 'decay' (struck / plucked, dies away), 'short' (very short),
           'swell' (slow attack), 'perc' (unpitched hit),
  bright - 0 dark .. 1 bright.
describe(name, bank, program) gives the description of any slot: the program's entry, refined by what its
GS / XG variation name says (detuned, octave, muted, layered with strings, ...)."""
import re

P = {}
def g(prog, name, desc, tags, reg, art, bright):
    P[prog] = dict(name=name, desc=desc, tags=tags, reg=reg, art=art, bright=bright)

# ---------------------------------------------------------------- pianos 0-7
g(0, 'Acoustic Grand Piano', 'A concert grand: a hammered, felt-on-steel attack with a clear pitched ping, a full woody body, '
  'then a long, smooth exponential decay; rich even and odd harmonics that soften as the note dies; low notes boom, high '
  'notes are short and glassy.', ['piano', 'epiano', 'harpsichord', 'mallet_bright'], (21, 108), 'decay', 0.55)
g(1, 'Bright Acoustic Piano', 'An upright or brightened grand: the same hammered attack and long decay as a grand piano but with '
  'more top end, a harder, more percussive edge and less low-end bloom - cuts through a pop mix.', ['piano', 'epiano', 'harpsichord'],
  (21, 108), 'decay', 0.75)
g(2, 'Electric Grand Piano', 'A Yamaha CP-style electric grand: a piano attack with a thinner, slightly nasal, chorused tone and a '
  'shorter, steadier decay; somewhere between an acoustic piano and an electric piano.', ['piano', 'epiano'], (28, 103), 'decay', 0.6)
g(3, 'Honky-tonk Piano', 'An out-of-tune saloon upright: two or three strings per note slightly detuned against each other, '
  'producing a wobbly beating chorus, bright and tinny, with a quick piano decay.', ['piano', 'epiano'], (28, 103), 'decay', 0.7)
g(4, 'Electric Piano 1', 'A Rhodes-type tine piano: a soft bell-like attack ("tine" ping) over a round, warm, almost sinusoidal '
  'body; mellow at low velocity, barking at high; long decay, often with gentle tremolo or chorus.', ['epiano', 'mallet_soft', 'piano', 'organ'],
  (28, 103), 'decay', 0.4)
g(5, 'Electric Piano 2', 'An FM (DX7) electric piano: a glassy, metallic bell attack with a clean sine-like sustain underneath, '
  'bright and sparkling, decaying evenly; very pure and digital.', ['epiano', 'mallet_bright', 'bell', 'celesta'], (28, 103), 'decay', 0.7)
g(6, 'Harpsichord', 'A plucked-string keyboard: a sharp, buzzy, nasal pluck with no velocity dynamics, very rich in high '
  'harmonics, a short metallic ring that dies quickly; baroque and jangly.', ['harpsichord', 'clav', 'guitar_steel', 'piano'], (29, 89), 'decay', 0.85)
g(7, 'Clavinet', 'A Hohner clavinet: a hard, percussive, twangy, funky pluck - bright and nasal like an electric guitar played '
  'with a pick, very short and staccato with a slightly quacky tone.', ['clav', 'harpsichord', 'guitar_clean', 'guitar_muted'], (29, 89), 'decay', 0.85)
# ---------------------------------------------------------------- chromatic percussion 8-15
g(8, 'Celesta', 'A keyboard glockenspiel with felt hammers: soft, sweet, pure bell tones in a high register, a gentle '
  'attack, a clear ringing decay; music-box like and twinkly.', ['celesta', 'musicbox', 'glockenspiel', 'bell', 'mallet_bright'], (60, 108), 'decay', 0.7)
g(9, 'Glockenspiel', 'Small steel bars struck with hard mallets: very high, piercing, bright metallic pings with a long '
  'clear ring; almost sine-like with inharmonic sparkle.', ['glockenspiel', 'celesta', 'musicbox', 'bell'], (72, 108), 'decay', 0.9)
g(10, 'Music Box', 'A wind-up music box comb: tiny plucked steel teeth, delicate high pings with a thin metallic ring and a '
  'quick decay, slightly detuned and toy-like.', ['musicbox', 'celesta', 'glockenspiel', 'kalimba'], (60, 108), 'decay', 0.8)
g(11, 'Vibraphone', 'Metal bars with resonator tubes: a soft mallet attack and a long, warm, pure, sustaining tone with a '
  'slow amplitude tremolo (motor) - jazzy and mellow.', ['vibraphone', 'mallet_soft', 'epiano', 'bell'], (53, 89), 'decay', 0.5)
g(12, 'Marimba', 'Rosewood bars with resonators struck by soft mallets: a woody, hollow, round "bonk" with a strong '
  'fundamental, a quick decay, warm and dark in the low notes.', ['marimba', 'xylophone', 'kalimba', 'mallet_soft'], (45, 96), 'decay', 0.4)
g(13, 'Xylophone', 'Hard wooden bars struck by hard mallets: a dry, bright, clicky, high wooden knock with a very short '
  'decay; brittle and cartoonish.', ['xylophone', 'marimba', 'woodblock_pitched', 'mallet_bright'], (65, 108), 'short', 0.75)
g(14, 'Tubular Bells', 'Orchestral chimes: long metal tubes struck with a mallet; a loud clangorous inharmonic attack and a '
  'long, majestic church-bell ring.', ['bell', 'chime', 'vibraphone', 'glockenspiel'], (60, 77), 'decay', 0.65)
g(15, 'Dulcimer', 'A hammered dulcimer / santur: many thin metal strings struck with light hammers - bright, shimmering, '
  'jangly, with chorusing double strings and a medium decay.', ['dulcimer', 'harpsichord', 'guitar_steel', 'koto', 'mallet_bright'], (60, 84), 'decay', 0.8)
# ---------------------------------------------------------------- organs 16-23
g(16, 'Drawbar Organ', 'A Hammond tonewheel organ: an instant on/off, perfectly steady tone built from sine drawbars, '
  'hollow and buzzy, with optional key-click and Leslie swirl; holds at full level until released.', ['organ', 'organ_reed', 'square_lead', 'accordion'],
  (36, 96), 'sustain', 0.5)
g(17, 'Percussive Organ', 'A Hammond with percussion: the same steady drawbar tone plus a bright decaying harmonic click on '
  'each attack - punchy, jazzy, a "chick" at the start of every note.', ['organ', 'epiano', 'square_lead'], (36, 96), 'sustain', 0.6)
g(18, 'Rock Organ', 'An overdriven Hammond through a Leslie: gritty, bright, aggressive steady tone with a fast rotary '
  'swirl; screaming in the high register.', ['organ', 'saw_lead', 'square_lead', 'accordion'], (36, 96), 'sustain', 0.75)
g(19, 'Church Organ', 'A pipe organ: grand, solemn, steady flue pipes with many octaves stacked (16\', 8\', 4\', 2\'), a '
  'slight breath at the attack, huge sustained chords in a reverberant space.', ['organ_pipe', 'organ', 'choir', 'strings', 'flute'],
  (24, 96), 'sustain', 0.55)
g(20, 'Reed Organ', 'A harmonium / pump organ: a soft, reedy, breathy steady tone, slightly nasal, gentle and old-fashioned.',
  ['organ_reed', 'accordion', 'harmonica', 'organ', 'clarinet'], (36, 96), 'sustain', 0.45)
g(21, 'Accordion', 'A French musette accordion: free reeds tuned slightly apart for a wavering, beating, nasal, bright and '
  'buzzy sustained tone; folk and café.', ['accordion', 'organ_reed', 'harmonica', 'organ'], (41, 89), 'sustain', 0.65)
g(22, 'Harmonica', 'A blues harp: a single reedy, breathy, nasal tone, bendy and expressive, with a slight growl; '
  'mid-high register melodies.', ['harmonica', 'accordion', 'organ_reed', 'oboe', 'sax'], (60, 84), 'sustain', 0.65)
g(23, 'Tango Accordion', 'A bandoneon: a darker, mellower, rounder accordion tone, less beating than the musette, '
  'melancholy.', ['accordion', 'organ_reed', 'harmonica', 'organ'], (41, 89), 'sustain', 0.5)
# ---------------------------------------------------------------- guitars 24-31
g(24, 'Acoustic Guitar (nylon)', 'A classical Spanish guitar: soft, round, warm finger-plucked nylon strings - a gentle '
  'thumb attack and a mellow, woody decay, little high treble.', ['guitar_nylon', 'guitar_steel', 'harp', 'koto', 'pizzicato'], (40, 84), 'decay', 0.4)
g(25, 'Acoustic Guitar (steel)', 'A folk steel-string guitar: a bright, crisp, jangly pick attack and a ringing metallic '
  'decay with a full wooden body - strummed chords or picked lines.', ['guitar_steel', 'guitar_nylon', 'guitar_clean', 'harpsichord', 'dulcimer'],
  (40, 84), 'decay', 0.7)
g(26, 'Electric Guitar (jazz)', 'A hollow-body jazz guitar on the neck pickup: warm, round, mellow, slightly muffled, '
  'clean, with a soft attack and moderate sustain.', ['guitar_clean', 'guitar_nylon', 'epiano', 'bass_finger'], (40, 86), 'decay', 0.35)
g(27, 'Electric Guitar (clean)', 'A Stratocaster-style clean electric: bright, glassy, chiming single-coil tone, a clear '
  'pick attack and a long smooth sustain, often chorused.', ['guitar_clean', 'guitar_steel', 'epiano', 'harpsichord'], (40, 86), 'decay', 0.65)
g(28, 'Electric Guitar (muted)', 'A palm-muted electric: a short, dull, chunky, percussive "chuck" - the pick attack with the '
  'string choked immediately; funky rhythmic stabs.', ['guitar_muted', 'guitar_clean', 'clav', 'bass_pick', 'pizzicato'], (40, 76), 'short', 0.45)
g(29, 'Overdriven Guitar', 'A crunchy overdriven electric: moderately distorted, warm, compressed and singing, with a '
  'thick harmonic fuzz and long sustain; classic rock lead or rhythm.', ['guitar_dist', 'guitar_over', 'saw_lead', 'organ'], (40, 86), 'sustain', 0.7)
g(30, 'Distortion Guitar', 'A heavily distorted high-gain electric: saturated, buzzing, aggressive, compressed to a '
  'steady roar with endless sustain; power chords and metal riffs.', ['guitar_dist', 'saw_lead', 'guitar_over', 'synth_brass'], (40, 86), 'sustain', 0.85)
g(31, 'Guitar Harmonics', 'Natural guitar harmonics: pure, bell-like, glassy high tones with a soft attack and a ringing '
  'decay, almost sine-like.', ['guitar_harm', 'bell', 'celesta', 'flute', 'glockenspiel'], (52, 96), 'decay', 0.6)
# ---------------------------------------------------------------- basses 32-39
g(32, 'Acoustic Bass', 'An upright double bass played pizzicato: a deep, round, woody thump with a soft attack and a '
  'warm, quick decay; jazz walking lines.', ['bass_acoustic', 'bass_finger', 'pizzicato', 'bass_fretless'], (28, 55), 'decay', 0.25)
g(33, 'Electric Bass (finger)', 'A Fender bass played with fingers: round, warm, full low end with a soft attack, a '
  'medium sustain and a little growl.', ['bass_finger', 'bass_pick', 'bass_acoustic', 'bass_fretless', 'bass_synth'], (28, 60), 'decay', 0.35)
g(34, 'Electric Bass (pick)', 'An electric bass played with a pick: punchier, brighter attack with a clicky edge, tight '
  'and defined low end; rock lines.', ['bass_pick', 'bass_finger', 'bass_slap', 'bass_synth'], (28, 60), 'decay', 0.5)
g(35, 'Fretless Bass', 'A fretless electric bass: smooth, singing, "mwah" tone with sliding notes, warm and vocal, '
  'longer sustain and a softer attack.', ['bass_fretless', 'bass_finger', 'bass_acoustic', 'bass_synth'], (28, 60), 'decay', 0.35)
g(36, 'Slap Bass 1', 'A slapped bass: a percussive thumb-slap thwack with a bright metallic snap over a deep tone; funky.',
  ['bass_slap', 'bass_pick', 'bass_finger', 'bass_synth'], (28, 60), 'decay', 0.65)
g(37, 'Slap Bass 2', 'A popped bass: brighter, harder, more metallic slap-and-pop articulation, very percussive.',
  ['bass_slap', 'bass_pick', 'bass_synth'], (28, 60), 'decay', 0.75)
g(38, 'Synth Bass 1', 'An analog synth bass (Minimoog / SH-101): a fat sawtooth or square bass with a filter that snaps '
  'open on the attack and closes - punchy, thick, electronic, steady or short.', ['bass_synth', 'saw_lead', 'square_lead', 'bass_pick', 'wave_psg'],
  (24, 60), 'decay', 0.55)
g(39, 'Synth Bass 2', 'A rounder or more resonant synth bass (TB-303 / DX "rubber" bass): a squelchy, rubbery, plucky '
  'electronic bass with a bouncy filter envelope.', ['bass_synth', 'wave_psg', 'square_lead', 'bass_finger'], (24, 60), 'decay', 0.5)
# ---------------------------------------------------------------- strings 40-47
g(40, 'Violin', 'A solo violin: a bowed, singing, bright and expressive tone with a soft bow attack, a sustained level '
  'with vibrato, rich upper harmonics and a slightly rough rosin edge.', ['strings_solo', 'strings', 'fiddle', 'oboe', 'synth_strings'], (55, 103), 'sustain', 0.7)
g(41, 'Viola', 'A solo viola: a bowed, darker, warmer, slightly nasal alto tone with vibrato and a gentle attack.',
  ['strings_solo', 'strings', 'cello', 'synth_strings'], (48, 91), 'sustain', 0.55)
g(42, 'Cello', 'A solo cello: a bowed, deep, rich, warm and singing tenor/bass tone with vibrato and a soft bow attack.',
  ['cello', 'strings_solo', 'strings', 'bass_acoustic', 'synth_strings'], (36, 76), 'sustain', 0.45)
g(43, 'Contrabass', 'A bowed double bass: a deep, dark, buzzy, sustained bass with a slow bow attack.',
  ['cello', 'strings', 'bass_acoustic', 'synth_strings'], (28, 55), 'sustain', 0.3)
g(44, 'Tremolo Strings', 'A string section bowing rapid tremolo: a shimmering, trembling, nervous sustained texture with a '
  'fast amplitude flutter.', ['strings_trem', 'strings', 'synth_strings', 'choir'], (40, 96), 'sustain', 0.6)
g(45, 'Pizzicato Strings', 'A string section plucked with fingers: short, dry, woody, pitched plucks with almost no '
  'sustain; light and playful.', ['pizzicato', 'guitar_nylon', 'harp', 'marimba', 'koto'], (36, 96), 'short', 0.45)
g(46, 'Orchestral Harp', 'A concert harp: a soft, round, plucked nylon/gut string with a bell-like clarity and a long, '
  'ringing decay; glissandi and arpeggios.', ['harp', 'guitar_nylon', 'koto', 'celesta', 'pizzicato'], (24, 103), 'decay', 0.5)
g(47, 'Timpani', 'Orchestral kettle drums: a deep, booming, pitched drum hit with a soft mallet thud and a long rumbling '
  'decay; rolls and accents.', ['timpani', 'tom', 'kick', 'taiko'], (36, 57), 'decay', 0.25)
# ---------------------------------------------------------------- ensemble 48-55
g(48, 'String Ensemble 1', 'A full orchestral string section: lush, warm, sustained bowed chords with a soft attack, rich '
  'harmonics, ensemble chorus and gentle vibrato.', ['strings', 'synth_strings', 'strings_solo', 'choir', 'pad'], (28, 96), 'sustain', 0.55)
g(49, 'String Ensemble 2', 'A slower, softer string section: a gradual swelling attack and a smooth, airy, legato '
  'sustain - pads of strings.', ['strings', 'synth_strings', 'pad', 'choir'], (28, 96), 'swell', 0.45)
g(50, 'Synth Strings 1', 'An analog string machine (Solina / OB-Xa): a buzzy, chorused, sawtooth ensemble with a soft '
  'attack and a bright, synthetic sustain.', ['synth_strings', 'strings', 'pad', 'saw_lead'], (36, 96), 'sustain', 0.6)
g(51, 'Synth Strings 2', 'A softer, darker synth string pad with a slow attack, warm and filtered.', ['synth_strings', 'pad', 'strings', 'choir'],
  (36, 96), 'swell', 0.45)
g(52, 'Choir Aahs', 'A mixed choir singing "aah": warm, breathy, sustained human voices in harmony with a soft attack '
  'and natural vibrato.', ['choir', 'voice_ooh', 'synth_voice', 'strings', 'pad'], (48, 79), 'sustain', 0.45)
g(53, 'Voice Oohs', 'Voices singing "ooh": a rounder, darker, closed-mouth vocal tone, soft and pure, sustained.',
  ['voice_ooh', 'choir', 'synth_voice', 'flute', 'pad'], (48, 79), 'sustain', 0.35)
g(54, 'Synth Voice', 'A synthesized vocal pad (vocoder / "vox"): an artificial, breathy, formant-filtered vowel tone, airy '
  'and electronic, sustained.', ['synth_voice', 'choir', 'voice_ooh', 'pad'], (48, 84), 'sustain', 0.5)
g(55, 'Orchestra Hit', 'A sampled orchestral stab: a huge, short, brassy-string chord hit with a sharp attack and a quick '
  'decay - one dramatic "bwah!".', ['orch_hit', 'brass_section', 'synth_brass', 'strings', 'cymbal_crash'], (48, 72), 'short', 0.75)
# ---------------------------------------------------------------- brass 56-63
g(56, 'Trumpet', 'A solo trumpet: a bright, brassy, piercing, buzzy tone with a crisp tongued attack and a strong '
  'sustain; fanfares and melodies.', ['trumpet', 'brass_section', 'synth_brass', 'horn', 'sax'], (54, 86), 'sustain', 0.8)
g(57, 'Trombone', 'A tenor trombone: a warm, broad, buzzy brass tone in the middle-low register, smooth slide, round attack.',
  ['trombone', 'brass_section', 'horn', 'tuba', 'synth_brass'], (40, 72), 'sustain', 0.6)
g(58, 'Tuba', 'A tuba: a deep, round, soft, fat brass bass tone; oom-pah bass lines.', ['tuba', 'trombone', 'horn', 'bass_synth', 'brass_section'],
  (28, 58), 'sustain', 0.35)
g(59, 'Muted Trumpet', 'A trumpet with a harmon/cup mute: a thin, nasal, buzzy, distant, slightly "wah" tone, quieter and '
  'more focused.', ['trumpet_muted', 'trumpet', 'oboe', 'synth_brass', 'harmonica'], (54, 82), 'sustain', 0.7)
g(60, 'French Horn', 'An orchestral horn: a mellow, round, noble, warm brass tone with a soft attack, distant and heroic.',
  ['horn', 'trombone', 'brass_section', 'tuba', 'strings'], (41, 77), 'sustain', 0.4)
g(61, 'Brass Section', 'A big band brass section: trumpets and trombones together - punchy, bright, loud stabs and swells '
  'in harmony.', ['brass_section', 'trumpet', 'synth_brass', 'trombone', 'orch_hit'], (36, 84), 'sustain', 0.75)
g(62, 'Synth Brass 1', 'An analog synth brass (Oberheim / Jupiter): a fat, bright, buzzy sawtooth stack with a filter swell '
  'on the attack - punchy 80s brass stabs.', ['synth_brass', 'saw_lead', 'brass_section', 'synth_strings'], (36, 84), 'sustain', 0.75)
g(63, 'Synth Brass 2', 'A softer, warmer synth brass pad with a slower attack and a smoother, rounder tone.',
  ['synth_brass', 'brass_section', 'saw_lead', 'pad'], (36, 84), 'swell', 0.55)
# ---------------------------------------------------------------- reed 64-71
g(64, 'Soprano Sax', 'A soprano saxophone: a bright, sweet, slightly nasal and piercing reed tone, smooth legato melodies.',
  ['sax', 'oboe', 'clarinet', 'trumpet', 'harmonica'], (54, 87), 'sustain', 0.7)
g(65, 'Alto Sax', 'An alto saxophone: a warm but edgy, breathy, reedy and expressive tone with a growl - jazz and pop solos.',
  ['sax', 'clarinet', 'trumpet', 'oboe', 'harmonica'], (49, 81), 'sustain', 0.6)
g(66, 'Tenor Sax', 'A tenor saxophone: a fuller, huskier, breathier reed tone in the middle register, smoky and soulful.',
  ['sax', 'clarinet', 'trombone', 'horn'], (44, 76), 'sustain', 0.55)
g(67, 'Baritone Sax', 'A baritone saxophone: a deep, gruff, honking reed bass tone.', ['sax', 'bassoon', 'tuba', 'trombone'],
  (36, 69), 'sustain', 0.45)
g(68, 'Oboe', 'An oboe: a thin, nasal, penetrating, plaintive double-reed tone with a focused, reedy buzz.',
  ['oboe', 'clarinet', 'sax', 'harmonica', 'trumpet_muted'], (58, 91), 'sustain', 0.6)
g(69, 'English Horn', 'An English horn (cor anglais): a darker, warmer, more mournful oboe tone in the alto register.',
  ['oboe', 'clarinet', 'sax', 'bassoon'], (52, 81), 'sustain', 0.5)
g(70, 'Bassoon', 'A bassoon: a dry, woody, slightly comical double-reed tone in the bass/tenor register.', ['bassoon', 'clarinet', 'oboe', 'sax', 'tuba'],
  (34, 72), 'sustain', 0.4)
g(71, 'Clarinet', 'A clarinet: a smooth, hollow, woody tone dominated by odd harmonics - dark and round in the low '
  'register, sweet and clear above.', ['clarinet', 'oboe', 'flute', 'square_lead', 'sax'], (50, 91), 'sustain', 0.45)
# ---------------------------------------------------------------- pipe 72-79
g(72, 'Piccolo', 'A piccolo: a very high, bright, piercing, pure flute tone with a little breath; marches and trills.',
  ['piccolo', 'flute', 'whistle_tone', 'recorder', 'ocarina'], (74, 108), 'sustain', 0.75)
g(73, 'Flute', 'A concert flute: an airy, pure, almost sine-like tone with a breathy chiff at the attack and gentle vibrato; '
  'soft and floating.', ['flute', 'recorder', 'piccolo', 'ocarina', 'panflute', 'whistle_tone'], (60, 96), 'sustain', 0.4)
g(74, 'Recorder', 'A recorder: a simple, pure, hollow, slightly breathy wooden pipe tone - childlike, no vibrato.',
  ['recorder', 'flute', 'ocarina', 'panflute', 'whistle_tone'], (60, 96), 'sustain', 0.35)
g(75, 'Pan Flute', 'Pan pipes: a breathy, airy, hollow tone with a strong chiff attack and a soft sustained whistle; '
  'Andean.', ['panflute', 'flute', 'recorder', 'ocarina', 'shakuhachi'], (60, 96), 'sustain', 0.4)
g(76, 'Blown Bottle', 'Air blown across a bottle: a very breathy, hollow, dark, pure tone with lots of wind noise.',
  ['bottle', 'flute', 'panflute', 'ocarina', 'voice_ooh'], (60, 96), 'sustain', 0.3)
g(77, 'Shakuhachi', 'A Japanese bamboo flute: a breathy, airy, expressive tone with a strong noisy attack and pitch bends.',
  ['shakuhachi', 'panflute', 'flute', 'recorder'], (55, 96), 'sustain', 0.45)
g(78, 'Whistle', 'Human whistling: a very pure, high, sine-like tone with vibrato and a soft onset.', ['whistle_tone', 'flute', 'piccolo', 'ocarina', 'sine_lead'],
  (60, 96), 'sustain', 0.4)
g(79, 'Ocarina', 'An ocarina: a pure, round, hollow, sweet clay-pipe tone, very few harmonics, gentle.', ['ocarina', 'flute', 'recorder', 'whistle_tone', 'sine_lead'],
  (60, 96), 'sustain', 0.3)
# ---------------------------------------------------------------- synth lead 80-87
g(80, 'Lead 1 (square)', 'A square-wave synth lead: a hollow, buzzy, reedy, chiptune-like tone made only of odd harmonics, '
  'instant attack and steady sustain.', ['pulse_psg', 'square_lead', 'clarinet', 'organ'], (48, 96), 'sustain', 0.65)
g(81, 'Lead 2 (sawtooth)', 'A sawtooth synth lead: a bright, buzzy, brassy tone with all harmonics, instant attack and a '
  'steady, cutting sustain.', ['saw_lead', 'synth_brass', 'wave_psg', 'pulse_psg', 'guitar_dist'], (48, 96), 'sustain', 0.8)
g(82, 'Lead 3 (calliope)', 'A calliope / steam whistle lead: a breathy, pure, flute-like synth tone with a hint of chiff.',
  ['flute', 'whistle_tone', 'ocarina', 'sine_lead', 'pulse_psg'], (60, 96), 'sustain', 0.4)
g(83, 'Lead 4 (chiff)', 'A chiff lead: a pure synth tone with a short breathy noise burst on the attack.', ['sine_lead', 'flute', 'pulse_psg', 'square_lead'],
  (60, 96), 'sustain', 0.45)
g(84, 'Lead 5 (charang)', 'A charang lead: a bright, plucky, guitar-like synth lead - a distorted, twangy sawtooth with a '
  'quick decay to sustain.', ['saw_lead', 'guitar_dist', 'pulse_psg', 'guitar_clean'], (48, 96), 'decay', 0.75)
g(85, 'Lead 6 (voice)', 'A vocal synth lead: a soft, breathy, formant-shaped "aah" synth tone.', ['synth_voice', 'choir', 'voice_ooh', 'sine_lead'],
  (55, 90), 'sustain', 0.45)
g(86, 'Lead 7 (fifths)', 'A fifths lead: two oscillators a perfect fifth apart, a hollow, powerful, open-sounding lead.',
  ['saw_lead', 'pulse_psg', 'square_lead', 'organ'], (48, 90), 'sustain', 0.65)
g(87, 'Lead 8 (bass + lead)', 'A bass-plus-lead: a thick sawtooth lead layered with its octave below - fat, punchy, '
  'usable for bass lines and leads.', ['saw_lead', 'bass_synth', 'wave_psg', 'pulse_psg'], (36, 84), 'sustain', 0.7)
# ---------------------------------------------------------------- synth pad 88-95
g(88, 'Pad 1 (new age)', 'A new-age pad: a warm, bell-like attack fading into a soft, airy, shimmering sustained pad.',
  ['pad', 'synth_strings', 'choir', 'epiano', 'bell'], (36, 96), 'swell', 0.5)
g(89, 'Pad 2 (warm)', 'A warm pad: a soft, slow-attack, mellow, filtered sawtooth pad, round and comforting.',
  ['pad', 'synth_strings', 'strings', 'choir', 'voice_ooh'], (36, 96), 'swell', 0.35)
g(90, 'Pad 3 (polysynth)', 'A polysynth pad: a bright, chorused, brassy-stringy analog chord pad with a moderate attack.',
  ['synth_strings', 'pad', 'synth_brass', 'saw_lead'], (36, 96), 'sustain', 0.6)
g(91, 'Pad 4 (choir)', 'A choir pad: a dreamy, sustained, breathy synthetic choir.', ['choir', 'synth_voice', 'voice_ooh', 'pad'],
  (40, 90), 'swell', 0.4)
g(92, 'Pad 5 (bowed)', 'A bowed-glass pad: a slow, swelling, glassy, metallic-yet-soft sustained tone.', ['pad', 'synth_strings', 'strings', 'bell'],
  (40, 96), 'swell', 0.5)
g(93, 'Pad 6 (metallic)', 'A metallic pad: a bright, ringing, inharmonic, resonant sustained texture.', ['pad', 'bell', 'synth_strings', 'saw_lead'],
  (40, 96), 'sustain', 0.65)
g(94, 'Pad 7 (halo)', 'A halo pad: an airy, angelic, choir-like pad with a slow attack and a shimmering top.',
  ['choir', 'pad', 'synth_voice', 'voice_ooh'], (40, 96), 'swell', 0.45)
g(95, 'Pad 8 (sweep)', 'A sweep pad: a sustained pad with a slow, resonant filter sweep moving through the harmonics.',
  ['pad', 'synth_strings', 'saw_lead', 'synth_brass'], (36, 96), 'swell', 0.55)
# ---------------------------------------------------------------- synth effects 96-103
g(96, 'FX 1 (rain)', 'Rain: a bright, tinkly, plucky bell-and-noise texture with a long tail, like water drops.',
  ['bell', 'celesta', 'mallet_bright', 'pad', 'noise_psg'], (48, 96), 'decay', 0.7)
g(97, 'FX 2 (soundtrack)', 'Soundtrack: a slow, dark, evolving cinematic pad.', ['pad', 'synth_strings', 'strings', 'choir'],
  (36, 90), 'swell', 0.4)
g(98, 'FX 3 (crystal)', 'Crystal: a glassy, sparkling, bell-like synth with a bright attack and a ringing tail.',
  ['bell', 'celesta', 'glockenspiel', 'epiano', 'musicbox'], (60, 100), 'decay', 0.8)
g(99, 'FX 4 (atmosphere)', 'Atmosphere: a plucked, guitar-like attack over a soft airy pad.', ['pad', 'guitar_clean', 'epiano', 'harp'],
  (36, 96), 'decay', 0.5)
g(100, 'FX 5 (brightness)', 'Brightness: a bright, shimmering, sustained synth pad with a sparkling top end.',
  ['pad', 'synth_strings', 'bell', 'choir'], (48, 96), 'sustain', 0.75)
g(101, 'FX 6 (goblins)', 'Goblins: an eerie, slowly evolving, bubbling, otherworldly synth texture.', ['pad', 'sfx_pitched', 'synth_voice'],
  (36, 90), 'swell', 0.45)
g(102, 'FX 7 (echoes)', 'Echoes: a plucky synth tone repeated by echoes, fading.', ['pulse_psg', 'pad', 'epiano', 'bell'],
  (48, 96), 'decay', 0.6)
g(103, 'FX 8 (sci-fi)', 'Sci-fi: a strange, metallic, modulated synth tone with pitch wobble.', ['sfx_pitched', 'pad', 'pulse_psg', 'bell'],
  (48, 96), 'sustain', 0.65)
# ---------------------------------------------------------------- ethnic 104-111
g(104, 'Sitar', 'A sitar: a bright, buzzy, twangy plucked string with a characteristic "jawari" buzz and sympathetic ring.',
  ['sitar', 'guitar_steel', 'harpsichord', 'koto', 'shamisen'], (48, 84), 'decay', 0.8)
g(105, 'Banjo', 'A banjo: a bright, sharp, metallic, plunky pluck with a very fast decay; bluegrass rolls.',
  ['banjo', 'guitar_steel', 'shamisen', 'harpsichord', 'koto'], (48, 84), 'decay', 0.8)
g(106, 'Shamisen', 'A shamisen: a sharp, percussive, twangy Japanese plucked lute with a dry buzzy attack.',
  ['shamisen', 'banjo', 'koto', 'guitar_steel', 'sitar'], (50, 84), 'decay', 0.7)
g(107, 'Koto', 'A koto: a Japanese zither - bright, clear, plucked silk strings with a twangy attack and a resonant decay.',
  ['koto', 'harp', 'guitar_nylon', 'shamisen', 'dulcimer'], (55, 89), 'decay', 0.6)
g(108, 'Kalimba', 'A kalimba (thumb piano): soft, plucked metal tines, a warm, woody, bell-like tone with a quick decay.',
  ['kalimba', 'marimba', 'musicbox', 'celesta', 'mallet_soft'], (60, 96), 'decay', 0.5)
g(109, 'Bagpipe', 'Bagpipes: a loud, nasal, buzzy, reedy chanter with a constant drone underneath.', ['bagpipe', 'accordion', 'oboe', 'organ_reed'],
  (55, 81), 'sustain', 0.75)
g(110, 'Fiddle', 'A folk fiddle: a bright, scratchy, lively bowed violin tone.', ['fiddle', 'strings_solo', 'strings', 'oboe'],
  (55, 96), 'sustain', 0.75)
g(111, 'Shanai', 'A shehnai: a piercing, nasal, buzzy Indian double-reed oboe.', ['oboe', 'bagpipe', 'harmonica', 'sax'],
  (60, 88), 'sustain', 0.75)
# ---------------------------------------------------------------- percussive 112-119
g(112, 'Tinkle Bell', 'Tinkle bells: small, high, delicate jingling bells with a bright, short ring.', ['bell', 'glockenspiel', 'triangle', 'celesta', 'musicbox'],
  (72, 108), 'decay', 0.9)
g(113, 'Agogo', 'Agogo bells: two pitched metal cowbell-like bells, a bright, clanky, short metallic hit.', ['agogo', 'cowbell', 'bell', 'woodblock_pitched'],
  (60, 84), 'short', 0.75)
g(114, 'Steel Drums', 'Caribbean steel pan: a bright, round, ringing, slightly metallic pitched tone with a mellow decay.',
  ['steeldrum', 'mallet_bright', 'marimba', 'bell', 'kalimba'], (52, 88), 'decay', 0.6)
g(115, 'Woodblock', 'A pitched woodblock: a dry, hollow, high, very short wooden click.', ['woodblock_pitched', 'woodblock', 'xylophone', 'claves'],
  (60, 96), 'short', 0.6)
g(116, 'Taiko Drum', 'A taiko: a huge, deep, booming Japanese drum hit with a powerful attack and a long resonant decay.',
  ['taiko', 'timpani', 'tom', 'kick'], (36, 60), 'perc', 0.3)
g(117, 'Melodic Tom', 'A pitched tom-tom: a punchy, resonant drum hit with a pitched body, playable melodically.',
  ['tom', 'timpani', 'taiko', 'synth_drum'], (36, 72), 'perc', 0.4)
g(118, 'Synth Drum', 'An electronic drum (Simmons / 808 tom): a synthetic pitched "pew" or "boom" with a pitch drop.',
  ['synth_drum', 'tom', 'kick', 'sfx_pitched'], (36, 72), 'perc', 0.5)
g(119, 'Reverse Cymbal', 'A cymbal played backwards: a swelling, rising noisy whoosh that ends abruptly.', ['cymbal_rev', 'cymbal_crash', 'sfx_swoosh', 'noise_psg'],
  (48, 84), 'swell', 0.8)
# ---------------------------------------------------------------- sound effects 120-127
g(120, 'Guitar Fret Noise', 'Guitar fret / string squeak: a short scrape of fingers sliding on wound strings.', ['sfx_scrape', 'guitar_muted', 'sfx_swoosh', 'noise_psg'],
  (48, 84), 'short', 0.6)
g(121, 'Breath Noise', 'Breath: a soft, airy, noisy exhale.', ['sfx_breath', 'noise_psg', 'sfx_swoosh', 'shaker'], (48, 84), 'short', 0.6)
g(122, 'Seashore', 'Seashore: waves - a slowly rising and falling roar of broadband noise.', ['sfx_wind', 'crowd', 'noise_psg', 'applause'],
  (48, 84), 'sustain', 0.5)
g(123, 'Bird Tweet', 'Bird song: rapid, high, chirping whistles.', ['sfx_bird', 'whistle_tone', 'piccolo', 'sfx_pitched'], (72, 108), 'short', 0.85)
g(124, 'Telephone Ring', 'A telephone bell: a rapid, high, ringing electric bell.', ['sfx_phone', 'bell', 'pulse_psg', 'sfx_pitched'],
  (60, 96), 'sustain', 0.8)
g(125, 'Helicopter', 'A helicopter: a low, rhythmic, chopping whump of rotor blades over engine noise.', ['sfx_engine', 'noise_psg', 'sfx_wind'],
  (36, 72), 'sustain', 0.4)
g(126, 'Applause', 'Applause: a crowd clapping and cheering - dense, crackling broadband noise.', ['applause', 'crowd', 'noise_psg', 'clap'],
  (48, 84), 'sustain', 0.65)
g(127, 'Gunshot', 'A gunshot: a loud, sharp, explosive crack with a short noisy tail.', ['sfx_impact', 'snare', 'noise_psg', 'cymbal_crash'],
  (36, 72), 'perc', 0.6)


# ---------------------------------------------------------------- drum keys (GM, with the GS / SC-88 extensions)
D = {}
def d(note, name, desc, tags, bright):
    D[note] = dict(name=name, desc=desc, tags=tags, bright=bright)
d(25, 'Snare Roll', 'A snare drum roll: a continuous buzzing rattle of rapid snare strokes.', ['snare_roll', 'snare', 'noise_psg'], 0.6)
d(26, 'Finger Snap', 'A finger snap: a tiny, sharp, dry click.', ['snap', 'clap', 'rim', 'woodblock'], 0.7)
d(27, 'High Q', 'High Q: a short electronic laser "zip" blip, high and resonant.', ['synth_perc', 'sfx_pitched', 'rim', 'woodblock'], 0.8)
d(28, 'Slap', 'Slap: a sharp, flat, smacking hand or stick slap.', ['clap', 'snap', 'rim', 'woodblock'], 0.6)
d(29, 'Scratch Push', 'A DJ scratch forward: a short, gritty, upward-swooping vinyl scratch.', ['scratch', 'sfx_swoosh', 'synth_perc'], 0.6)
d(30, 'Scratch Pull', 'A DJ scratch back: a short, gritty, downward vinyl scratch.', ['scratch', 'sfx_swoosh', 'synth_perc'], 0.55)
d(31, 'Sticks', 'Drumsticks clicked together: a dry, bright wooden tick (count-in).', ['sticks', 'claves', 'rim', 'woodblock'], 0.7)
d(32, 'Square Click', 'A square-wave metronome click: a very short, hard electronic tick.', ['click', 'pulse_psg', 'rim', 'sticks'], 0.7)
d(33, 'Metronome Click', 'A metronome tick: a short, dry, woody or electronic click.', ['click', 'woodblock', 'rim', 'sticks'], 0.6)
d(34, 'Metronome Bell', 'A metronome bell: a short, bright, high bell ding on the downbeat.', ['bell', 'triangle', 'cowbell', 'agogo'], 0.8)
d(35, 'Acoustic Bass Drum', 'An acoustic kick drum (second kick): a deep, round, boomy thud with a soft beater, less click.', ['kick', 'tom_low', 'timpani', 'taiko'], 0.2)
d(36, 'Bass Drum 1', 'The main kick drum: a punchy, tight, deep thump with a beater click; the foundation of the beat.', ['kick', 'tom_low', 'taiko'], 0.25)
d(37, 'Side Stick', 'A side stick / cross-stick: the stick laid on the snare head clicking the rim - a short, woody, hollow "tock".', ['rim', 'woodblock', 'sticks', 'claves', 'snare'], 0.55)
d(38, 'Acoustic Snare', 'The main snare drum: a sharp crack of the head with the buzzing rattle of the snare wires, a mid-bodied backbeat.', ['snare', 'clap', 'snare_e', 'noise_psg'], 0.6)
d(39, 'Hand Clap', 'Hand claps: several people clapping together - a sharp, bright, papery, slightly spread smack.', ['clap', 'snare', 'snap', 'noise_psg'], 0.65)
d(40, 'Electric Snare', 'A second, brighter or electronic snare: a snappier, tighter, more processed crack.', ['snare_e', 'snare', 'clap', 'noise_psg'], 0.7)
d(41, 'Low Floor Tom', 'The lowest floor tom: a deep, boomy, resonant drum hit with a falling pitch.', ['tom_low', 'tom', 'timpani', 'kick'], 0.25)
d(42, 'Closed Hi-Hat', 'A closed hi-hat: a very short, tight, bright metallic "tsk" - the steady time-keeping tick.', ['hat_closed', 'noise_psg', 'shaker', 'hat_pedal'], 0.85)
d(43, 'High Floor Tom', 'A higher floor tom: a full, round, resonant tom hit, lower-middle pitch.', ['tom_low', 'tom', 'timpani'], 0.3)
d(44, 'Pedal Hi-Hat', 'A pedal hi-hat: the hats closed with the foot - a short, soft, dull "chick".', ['hat_pedal', 'hat_closed', 'noise_psg', 'shaker'], 0.7)
d(45, 'Low Tom', 'A low rack tom: a warm, resonant, mid-low tom hit.', ['tom', 'tom_low', 'timpani'], 0.35)
d(46, 'Open Hi-Hat', 'An open hi-hat: a sizzling, washy, sustained metallic "tssss" that rings for half a second or more.', ['hat_open', 'cymbal_ride', 'noise_psg', 'cymbal_crash'], 0.85)
d(47, 'Low-Mid Tom', 'A mid tom: a punchy, resonant tom hit in the middle register.', ['tom', 'tom_low', 'tom_high'], 0.4)
d(48, 'Hi-Mid Tom', 'A higher mid tom: a bright, punchy, resonant tom hit.', ['tom', 'tom_high'], 0.45)
d(49, 'Crash Cymbal 1', 'A crash cymbal: a loud, explosive, bright metallic wash with a long, shimmering decay - accents.', ['cymbal_crash', 'hat_open', 'cymbal_ride', 'noise_psg'], 0.85)
d(50, 'High Tom', 'The highest rack tom: a short, bright, high-pitched tom hit.', ['tom_high', 'tom', 'conga'], 0.5)
d(51, 'Ride Cymbal 1', 'A ride cymbal: a clear, pingy stick hit on the bow with a sustained, shimmering wash underneath.', ['cymbal_ride', 'hat_open', 'cymbal_crash', 'bell'], 0.8)
d(52, 'Chinese Cymbal', 'A china cymbal: a trashy, harsh, clangorous crash with a fast, gritty decay.', ['cymbal_china', 'cymbal_crash', 'hat_open', 'noise_psg'], 0.8)
d(53, 'Ride Bell', 'A ride bell: the cymbal\'s bell struck - a bright, clear, pitched metallic "ping".', ['cymbal_bell', 'cowbell', 'bell', 'agogo', 'cymbal_ride'], 0.85)
d(54, 'Tambourine', 'A tambourine: a bright, jingly shake of metal zils, crisp and rhythmic.', ['tambourine', 'shaker', 'hat_closed', 'noise_psg'], 0.85)
d(55, 'Splash Cymbal', 'A splash cymbal: a small, bright, fast crash with a short, splashy decay.', ['cymbal_splash', 'cymbal_crash', 'hat_open'], 0.85)
d(56, 'Cowbell', 'A cowbell: a hollow, clanky, pitched metallic "tonk" - short and cutting.', ['cowbell', 'agogo', 'cymbal_bell', 'woodblock'], 0.7)
d(57, 'Crash Cymbal 2', 'A second, different crash cymbal: an explosive bright wash.', ['cymbal_crash', 'cymbal_splash', 'hat_open', 'noise_psg'], 0.85)
d(58, 'Vibraslap', 'A vibraslap: a rattling, buzzy, clattering wooden-metal rattle that dies away.', ['vibraslap', 'shaker', 'guiro', 'sfx_misc'], 0.6)
d(59, 'Ride Cymbal 2', 'A second ride cymbal: a darker or brighter ping-and-wash ride.', ['cymbal_ride', 'hat_open', 'cymbal_crash'], 0.75)
d(60, 'Hi Bongo', 'A high bongo: a small, tight, bright hand-drum slap, high-pitched and short.', ['bongo', 'conga', 'tom_high', 'timbale'], 0.55)
d(61, 'Low Bongo', 'A low bongo: a slightly larger, rounder hand-drum tone.', ['bongo', 'conga', 'tom_high'], 0.45)
d(62, 'Mute Hi Conga', 'A muted high conga: a short, dry, slapped hand-drum tone, damped.', ['conga', 'bongo', 'tom_high'], 0.5)
d(63, 'Open Hi Conga', 'An open high conga: a ringing, round, resonant hand-drum tone.', ['conga', 'bongo', 'tom'], 0.45)
d(64, 'Low Conga', 'A low conga (tumba): a deep, round, resonant hand-drum tone.', ['conga', 'tom', 'tom_low'], 0.35)
d(65, 'High Timbale', 'A high timbale: a bright, metallic-shelled, ringing drum crack.', ['timbale', 'tom_high', 'snare', 'conga'], 0.65)
d(66, 'Low Timbale', 'A low timbale: a ringing, metallic-shelled drum hit, lower.', ['timbale', 'tom', 'conga'], 0.55)
d(67, 'High Agogo', 'A high agogo bell: a bright, pitched, clanky metal bell hit.', ['agogo', 'cowbell', 'cymbal_bell', 'bell'], 0.8)
d(68, 'Low Agogo', 'A low agogo bell: the lower bell of the pair.', ['agogo', 'cowbell', 'bell'], 0.7)
d(69, 'Cabasa', 'A cabasa: a dry, gritty, metallic-bead scrape, short and crisp.', ['shaker', 'cabasa', 'hat_closed', 'noise_psg'], 0.85)
d(70, 'Maracas', 'Maracas: a short, soft, dry, rattly seed shake.', ['shaker', 'cabasa', 'hat_closed', 'noise_psg'], 0.8)
d(71, 'Short Whistle', 'A short samba whistle: a very short, shrill, high pea-whistle blip.', ['whistle_ref', 'whistle_tone', 'sfx_pitched', 'piccolo'], 0.9)
d(72, 'Long Whistle', 'A long samba / referee whistle: a sustained, shrill, warbling high whistle blast.', ['whistle_ref', 'whistle_tone', 'piccolo'], 0.9)
d(73, 'Short Guiro', 'A short guiro: a quick, ratchety scrape on a ridged gourd.', ['guiro', 'shaker', 'sfx_scrape', 'vibraslap'], 0.6)
d(74, 'Long Guiro', 'A long guiro: a longer, slower ratchet scrape.', ['guiro', 'shaker', 'sfx_scrape'], 0.6)
d(75, 'Claves', 'Claves: two hardwood sticks struck - a bright, dry, high, pitched wooden click.', ['claves', 'woodblock', 'sticks', 'rim'], 0.7)
d(76, 'Hi Wood Block', 'A high wood block: a dry, hollow, high wooden "tok".', ['woodblock', 'claves', 'rim', 'woodblock_pitched'], 0.65)
d(77, 'Low Wood Block', 'A low wood block: a lower, hollower wooden "tok".', ['woodblock', 'claves', 'rim'], 0.55)
d(78, 'Mute Cuica', 'A muted cuica: a short, squeaky, high-pitched friction-drum "whoop".', ['cuica', 'sfx_pitched', 'voice_shout'], 0.6)
d(79, 'Open Cuica', 'An open cuica: a longer, lower, sliding friction-drum groan.', ['cuica', 'sfx_pitched', 'voice_shout'], 0.5)
d(80, 'Mute Triangle', 'A muted triangle: a short, bright, high metallic "ting" choked immediately.', ['triangle', 'bell', 'cymbal_bell', 'glockenspiel'], 0.9)
d(81, 'Open Triangle', 'An open triangle: a bright, high, pure metallic ring with a long decay.', ['triangle', 'bell', 'glockenspiel', 'cymbal_bell'], 0.9)
d(82, 'Shaker', 'A shaker: a soft, continuous, dry sandy rattle, rhythmic 16ths.', ['shaker', 'cabasa', 'hat_closed', 'noise_psg'], 0.8)
d(83, 'Jingle Bell', 'Sleigh / jingle bells: a cluster of small bells jingling.', ['bell', 'tambourine', 'triangle', 'shaker'], 0.85)
d(84, 'Bell Tree', 'A bell tree / mark tree: a glittering cascade of small bells.', ['bell', 'triangle', 'glockenspiel', 'tambourine'], 0.9)
d(85, 'Castanets', 'Castanets: a sharp, clicky, wooden double clack.', ['castanets', 'claves', 'woodblock', 'snap'], 0.7)
d(86, 'Mute Surdo', 'A muted surdo: a deep, damped Brazilian bass drum thud.', ['tom_low', 'kick', 'taiko', 'timpani'], 0.25)
d(87, 'Open Surdo', 'An open surdo: a deep, booming, resonant Brazilian bass drum.', ['tom_low', 'kick', 'taiko', 'timpani'], 0.25)
d(88, 'Applause', 'Applause (SC-88 extension): a crowd clapping.', ['applause', 'crowd', 'clap', 'noise_psg'], 0.6)


# ---------------------------------------------------------------- kit flavours (how the same key changes per kit)
KIT_STYLE = [
    (r'TR-?808|808', 'a Roland TR-808 drum machine: kick is a long, deep, sub-bass sine boom; snare a thin noisy snap with a tone; '
     'hats short metallic noise ticks; toms and congas pitched sine "boops"; cowbell a two-tone square clank',
     {'kick': ['kick_808', 'kick', 'synth_drum'], 'tom': ['synth_drum', 'tom'], 'hat_closed': ['noise_psg', 'hat_closed'],
      'hat_open': ['noise_psg', 'hat_open'], 'snare': ['snare_e', 'noise_psg', 'snare'], 'conga': ['synth_drum', 'conga']}),
    (r'TR-?909|909', 'a Roland TR-909: punchy kick with a click and a short boom; bright noisy snare; sampled crisp hats and crashes',
     {'kick': ['kick', 'kick_808'], 'snare': ['snare_e', 'snare', 'noise_psg']}),
    (r'TR-?606|TR-?707|CR-?78|ELECTR|Electro|DANCE|Dance|TECHNO|Techno|Trap|House|Digital|Simmons|Atomic|HIP ?HOP|Hiphop|JUNGLE|Jungle',
     'an electronic / drum-machine kit: synthetic kicks and snares, noise-based hats, pitched electronic toms',
     {'tom': ['synth_drum', 'tom'], 'hat_closed': ['noise_psg', 'hat_closed'], 'snare': ['snare_e', 'snare', 'noise_psg']}),
    (r'BRUSH|Brush|Swirls', 'a brush kit: snares played with wire brushes - soft swishes and sweeps instead of cracks',
     {'snare': ['snare_brush', 'shaker', 'snare', 'noise_psg']}),
    (r'JAZZ|Jazz', 'a jazz kit: small, open, ringing drums, a boomy kick, tuned-high toms, washy cymbals', {}),
    (r'ROOM|Room|Ambient|Studio', 'a room / ambient kit: acoustic drums with natural room reverb, open and live', {}),
    (r'POWER|Power|Metal|Djent|Slam|Funk|Pop|Reggae', 'a power / rock kit: big, gated, compressed acoustic drums, fat snare, punchy kick', {}),
    (r'ORCHESTRA|Orchestral', 'the orchestral kit: timpani across the tom keys, concert bass drum, concert snare, hand cymbals',
     {'tom': ['timpani', 'tom', 'taiko'], 'tom_low': ['timpani', 'taiko', 'tom_low'], 'tom_high': ['timpani', 'tom_high'],
      'kick': ['kick', 'taiko', 'timpani'], 'cymbal_crash': ['cymbal_crash', 'hat_open']}),
    (r'ETHNIC|Ethnic|ASIA|Asia|Raban|Dholki|Devol|Getabera|KICk', 'an ethnic / Asian kit: hand drums, taiko, gongs, frame drums, bells',
     {'tom': ['taiko', 'conga', 'tom'], 'kick': ['taiko', 'kick']}),
    (r'SFX|RHYTHM|Vocal|Meme|SNES|Junk|Racconta|Beatbox|DJ|Garage', 'a sound-effects / novelty kit: keys hold effects and voices',
     {}),
    (r'MT-32|CM-64|SC55', 'a vintage Roland MT-32 / SC-55 kit: short, dry, lo-fi early-90s drum samples', {}),
]

# variation-name modifiers: what the name tells about the sound (added to the description; may change the matching)
MODS = [
    (r'[Dd]etune|Det\.|Chorus|Chor|Wide|Wd|St\.|Stereo|w$', 'doubled with a slightly detuned copy for a wide, chorused shimmer', {'layer': 'detune'}),
    (r'Oct|8va|Octave', 'doubled an octave apart for a fuller, thicker tone', {'layer': 'octave'}),
    (r'Mute|Muted|Mt\.', 'played muted - shorter and duller', {'art': 'short'}),
    (r'Slow|Swell|Pad', 'with a slow, swelling attack', {'art': 'swell'}),
    (r'Bright|Brt|Hard', 'brighter and harder-edged', {'bright': +0.2}),
    (r'Soft|Mellow|Warm|Dark|Smooth', 'softer, darker and rounder', {'bright': -0.2}),
    (r'\+|&|/Str|Str\.|Strings', 'layered with a second instrument', {'layer': 'combo'}),
    (r'Dist|Fuzz|Drive|Power|Rock', 'distorted / overdriven', {'tags_front': ['guitar_dist', 'saw_lead']}),
    (r'Funk|Slap|Pop', 'funky and percussive', {}),
    (r'Synth|Syn\.|Analog|Analog|Saw|Square|Pulse|Sqr|Sine', 'electronic / synthesized', {}),
    (r'12-str|12str|Nylon\+Steel', 'a 12-string guitar: octave-paired steel strings, jangly and shimmering', {'layer': 'octave'}),
    (r'Ukulele|Mandolin', 'a small high plucked lute with a bright, short, tremolo-picked tone', {'tags_front': ['guitar_steel', 'banjo']}),
    (r'Harmonics|Harmnix', 'played as harmonics: pure bell-like high tones', {'tags_front': ['guitar_harm', 'bell']}),
    (r'Pizz', 'plucked pizzicato', {'tags_front': ['pizzicato'], 'art': 'short'}),
    (r'Choir|Voice|Vox|Aah|Ooh', 'with a vocal / choir character', {'tags_front': ['choir', 'voice_ooh']}),
    (r'Bell', 'with a bell-like attack', {'tags_front': ['bell']}),
    (r'Organ', 'organ-like', {'tags_front': ['organ']}),
    (r'Harpsi|Hpsd|Hps', 'harpsichord-like', {'tags_front': ['harpsichord']}),
    (r'Orch|Orchestra', 'orchestral', {}),
]

# whole-name overrides for slots whose name describes a different sound from their program (XG / GS SFX banks, kits)
SFX = [
    (r'Dog', 'a dog barking: short, gruff, voiced barks', ['sfx_animal', 'voice_shout', 'sfx_misc']),
    (r'Horse|Gallop', 'a horse whinny / galloping hooves', ['sfx_animal', 'woodblock', 'sfx_misc']),
    (r'Bird|Tweet', 'birds chirping: rapid high whistles', ['sfx_bird', 'whistle_tone']),
    (r'Rain', 'rain: a hiss of falling water drops', ['sfx_wind', 'noise_psg', 'applause']),
    (r'Thunder', 'thunder: a deep rumbling roar and crack', ['sfx_impact', 'timpani', 'noise_psg']),
    (r'Wind', 'wind: a breathy, whistling, swelling noise', ['sfx_wind', 'noise_psg', 'sfx_swoosh']),
    (r'Stream|Bubble|Water', 'water / bubbles: liquid gurgles', ['sfx_misc', 'noise_psg']),
    (r'Applause|Clap', 'applause: a crowd clapping', ['applause', 'crowd', 'clap']),
    (r'Laugh|Scream|Shout|Cheer|Crowd|Punch|Heart|Foot', 'crowd / human sounds: laughing, screaming, cheering', ['crowd', 'voice_shout', 'applause']),
    (r'Car|Engine|Train|Jet|Helicopter|Starship|Siren|Plane', 'machines / vehicles: engines, sirens and rotors', ['sfx_engine', 'noise_psg', 'sfx_pitched']),
    (r'Gun|Machine ?Gun|Laser|Explosion|Burst|Bang|Crash', 'weapons / impacts: gunshots, lasers, explosions', ['sfx_impact', 'synth_perc', 'noise_psg', 'snare']),
    (r'Phone|Telephone|Door|Scratch|Squeak|Creak', 'household effects: phones, doors, squeaks', ['sfx_phone', 'sfx_scrape', 'sfx_misc']),
    (r'Noise|White Noise|Cut Noise', 'noise: a burst of broadband hiss', ['noise_psg', 'hat_open', 'sfx_wind']),
    (r'One Note Jam|Jam', 'a sampled one-note jam: a pitched musical loop', ['sfx_pitched', 'pad']),
]


def kit_style(name):
    for rx, desc, sub in KIT_STYLE:
        if re.search(rx, name or ''): return desc, sub
    return 'a standard acoustic drum kit', {}


def describe(name, bank, prog):
    """the description and matching attributes of a melodic slot"""
    base = dict(P[prog])
    name = name or base['name']
    out = dict(name=name, desc=base['desc'], tags=list(base['tags']), reg=base['reg'], art=base['art'], bright=base['bright'],
               layer=None, kit=None)
    # Colombo / Bill90's put drum kits on melodic banks 125-127 for XG MSB 127 and GS: those slots are kits
    if re.search(r'\b(GS|XG) ?(Standard|Room|Power|Electro|Jazz|Brush|Orchestral|TR-?808|TR-?909|Dance|SFX|Classical|Ambient)', name):
        out['kit'] = name; out['desc'] = f'{name}: a drum kit placed on a melodic bank (' + kit_style(name)[0] + ')'
        return out
    for rx, desc, tags in SFX:
        if re.search(rx, name) and (bank >= 64 or prog >= 120 or '(XG)' in name):
            out.update(desc=f'{name}: {desc}', tags=tags + ['sfx_misc'], art='perc', reg='mid'); return out
    extra = []
    if name != base['name'] and name.split(' / ')[0] != base['name']:
        for rx, desc, eff in MODS:
            if re.search(rx, name):
                extra.append(desc)
                if 'layer' in eff and not out['layer']: out['layer'] = eff['layer']
                if 'art' in eff: out['art'] = eff['art']
                if 'bright' in eff: out['bright'] = max(0, min(1, out['bright'] + eff['bright']))
                if 'tags_front' in eff: out['tags'] = eff['tags_front'] + [t for t in out['tags'] if t not in eff['tags_front']]
        if out['layer'] == 'combo':          # "Piano+Strings": the second voice comes from the name
            second = [t for k, t in (('Str', 'strings'), ('Choir', 'choir'), ('Pad', 'pad'), ('Bell', 'bell'), ('Brass', 'brass_section'),
                                     ('EP', 'epiano'), ('Piano', 'piano'), ('Organ', 'organ'), ('Flute', 'flute'), ('Vibe', 'vibraphone')) if k in name]
            out['second'] = second[-1] if second else 'strings'
    out['desc'] = base['desc'] + (f' Variation "{name}": ' + '; '.join(extra) + '.' if extra else (f' ("{name}")' if name != base['name'] else ''))
    return out


def describe_key(kit_name, note):
    """the description and matching attributes of a drum-kit key"""
    base = D.get(note)
    style, sub = kit_style(kit_name)
    if base is None:
        return dict(name=f'key {note}', desc=f'{kit_name}, key {note}: outside the GM drum map (left empty or mapped to the nearest effect)',
                    tags=['sfx_misc', 'noise_psg'], bright=0.5)
    tags = list(base['tags'])
    for t0 in list(tags[:1]):
        for k, v in sub.items():
            if t0 == k or t0.startswith(k): tags = v + [t for t in tags if t not in v]
    if re.search(r'ORCHESTRA|Orchestral', kit_name or '') and 41 <= note <= 53 and note in (41, 43, 45, 47, 48, 50):
        return dict(name=f'Timpani ({base["name"]} key)', desc=f'{kit_name}: timpani on the {base["name"]} key - a deep, pitched, '
                    'booming kettle-drum hit with a long rumble.', tags=['timpani', 'taiko', 'tom'], bright=0.3)
    return dict(name=base['name'], desc=f'{kit_name or "Standard kit"} ({style}) - {base["name"]}: {base["desc"]}', tags=tags, bright=base['bright'])
