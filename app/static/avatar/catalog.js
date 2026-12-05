// Everything the person can choose for Rafiq (2.5D): the two characters, their outfits by category,
// accessories, colours, expressions and actions. Pure data, shared by the engine (index.js), the
// editor (studio.js) and the preference store (prefs.js). Art: avatar/art/<character>/ (see
// design/avatar25d/README.md for how it is made).

export const ART = "/static/avatar/art";
// bump when the pictures change (2026-12-05b: lip-sync mouths are only the lips on the smile's own beard and moustache), so no phone keeps the old ones
export const ART_VERSION = "2026-12-05c";

// geometry of each character's art (pixels of the stored layers, see art/<character>/manifest.json)
export const CHARACTERS = {
  male: { id: "male", label: "Male", defaultOutfit: "jebba_white", size: [616, 621], neck: [277, 444], eyes: [[252, 234], [359, 234]], headTop: 30, mouth: [302, 352, 90, 60] },
  female: { id: "female", label: "Female", defaultOutfit: "dress_cream", size: [616, 621], neck: [303, 378], eyes: [[244, 214], [356, 212]], headTop: 40, mouth: [302, 326, 76, 50] },
};

export const CATEGORIES = [
  { id: "traditional", label: "Traditional", icon: "🧵" },
  { id: "casual", label: "Casual", icon: "👕" },
  { id: "formal", label: "Formal", icon: "👔" },
  { id: "summer", label: "Summer", icon: "☀️" },
];

// gestures: poses drawn for this outfit (other outfits act them out with motion and effects)
export const OUTFITS = {
  male: [
    { id: "jebba_white", cat: "traditional", label: "White jebba", gestures: ["wave", "thumbs", "heart"] },
    { id: "jebba_burgundy", cat: "traditional", label: "Burgundy jebba", gestures: ["wave", "thumbs", "heart"] },
    { id: "jebba_sand", cat: "traditional", label: "Sand jebba" },
    { id: "jebba_teal", cat: "traditional", label: "Teal jebba" },
    { id: "hoodie_cream", cat: "casual", label: "Cream hoodie" },
    { id: "hoodie_black", cat: "casual", label: "Black hoodie" },
    { id: "sweater_green", cat: "casual", label: "Green sweater" },
    { id: "shirt_red", cat: "casual", label: "Red shirt" },
    { id: "suit_black", cat: "formal", label: "Black suit" },
    { id: "shirt_tie", cat: "formal", label: "Shirt and tie" },
    { id: "sweater_navy", cat: "formal", label: "Navy sweater" },
    { id: "shirt_lavender", cat: "formal", label: "Lavender shirt" },
    { id: "linen_sky", cat: "summer", label: "Blue linen shirt" },
    { id: "linen_beige", cat: "summer", label: "Beige linen shirt" },
    { id: "polo_olive", cat: "summer", label: "Olive polo" },
  ],
  female: [
    { id: "dress_cream", cat: "traditional", label: "Cream kaftan" },
    { id: "kaftan_burgundy", cat: "traditional", label: "Burgundy kaftan" },
    { id: "kaftan_teal", cat: "traditional", label: "Teal kaftan" },
    { id: "dress_white", cat: "traditional", label: "White dress" },
    { id: "hoodie_cream", cat: "casual", label: "Cream hoodie" },
    { id: "cardigan_rose", cat: "casual", label: "Rose cardigan" },
    { id: "sweater_sage", cat: "casual", label: "Sage sweater" },
    { id: "blazer_navy", cat: "formal", label: "Navy blazer" },
    { id: "blouse_black", cat: "formal", label: "Black blouse" },
    { id: "coat_camel", cat: "formal", label: "Camel coat" },
    { id: "tunic_sky", cat: "summer", label: "Blue tunic" },
    { id: "blouse_yellow", cat: "summer", label: "Yellow blouse" },
    { id: "tunic_white", cat: "summer", label: "White tunic" },
  ],
};

// the expressions, in the order of the expressions screen; `head` is the art layer that shows it
export const EXPRESSIONS = [
  { id: "smile", label: "Smile", head: "smile" },
  { id: "content", label: "Content", head: "blink" },
  { id: "listening", label: "Listening", head: "listening" },
  { id: "surprised", label: "Surprised", head: "surprised" },
  { id: "thinking", label: "Thinking", head: "thinking" },
  { id: "encouraging", label: "Encouraging", head: "encouraging" },
  { id: "happy", label: "Happy", head: "happy" },
  { id: "concerned", label: "Concerned", head: "concerned" },
  { id: "laughing", label: "Laughing", head: "laughing" },
  { id: "speaking", label: "Speaking", head: "ah" },
];

// accessories: glasses (both characters; the man wears no chechia)
export const GLASSES = [
  { id: "none", label: "No glasses" },
  { id: "round", label: "Round glasses" },
  { id: "square", label: "Square glasses" },
  { id: "sun", label: "Sunglasses" },
];

// headwear for the woman: no hijab by default (her hair shows), the hijab is an accessory.
// "none" uses the *_hair art layers (scripts/build_rafika_hair.py)
export const HEADWEAR = [
  { id: "none", label: "No hijab" },
  { id: "hijab", label: "Hijab" },
];

// colours
export const OUTFIT_COLORS = [
  { id: "original", label: "Original", color: null },
  { id: "white", label: "White", color: "#f1ede4" },
  { id: "sand", label: "Sand", color: "#cdb38a" },
  { id: "rose", label: "Rose", color: "#d48f99" },
  { id: "terracotta", label: "Terracotta", color: "#b8613f" },
  { id: "burgundy", label: "Burgundy", color: "#7a2233" },
  { id: "sage", label: "Sage", color: "#7f9e7a" },
  { id: "olive", label: "Olive", color: "#5d6b3a" },
  { id: "sky", label: "Sky", color: "#8db6dc" },
  { id: "navy", label: "Navy", color: "#2f3c63" },
  { id: "plum", label: "Plum", color: "#6b4570" },
  { id: "charcoal", label: "Charcoal", color: "#3d3d42" },
];
export const HIJAB_COLORS = [
  { id: "original", label: "Beige", color: null, swatch: "#c4a891" },
  { id: "white", label: "White", color: "#f0ebe3" },
  { id: "rose", label: "Rose", color: "#d9a3a8" },
  { id: "sage", label: "Sage", color: "#9db39a" },
  { id: "sky", label: "Sky", color: "#9fbfdd" },
  { id: "lavender", label: "Lavender", color: "#b4a4d2" },
  { id: "navy", label: "Navy", color: "#34416a" },
  { id: "black", label: "Black", color: "#2d2a2c" },
];
export const SKIN_TONES = [
  { id: "original", label: "Original", tone: [1, 1, 1], swatch: "#e2a986" },
  { id: "light", label: "Lighter", tone: [1.08, 1.06, 1.05], swatch: "#efc4a5" },
  { id: "tan", label: "Tan", tone: [0.9, 0.82, 0.76], swatch: "#c48b65" },
  { id: "deep", label: "Deep", tone: [0.72, 0.6, 0.53], swatch: "#9a6646" },
];

// actions (emoji are decoration only; every button has a text label)
export const GESTURES = [
  { id: "wave", label: "Wave", emoji: "👋" },
  { id: "thumbsUp", label: "Thumbs up", emoji: "👍" },
  { id: "celebrate", label: "Celebrate", emoji: "🎉" },
  { id: "heart", label: "Thank you", emoji: "❤️" },
  { id: "laugh", label: "Laugh", emoji: "😄" },
  { id: "nod", label: "Nod", emoji: "🙂" },
  { id: "clap", label: "Clap", emoji: "👏" },
  { id: "dance", label: "Dance", emoji: "💃" },
  { id: "think", label: "Think", emoji: "🤔" },
  { id: "surprise", label: "Surprise", emoji: "😮" },
  { id: "encourage", label: "Encourage", emoji: "💪" },
  { id: "goodbye", label: "Goodbye", emoji: "🙋" },
];

const look = (outfit, o = {}) => Object.assign({ outfit, outfitColor: "original", headwear: "none", hijab: "original", glasses: "none", skin: "original" }, o);
export const DEFAULT_PREFS = { character: "male", looks: { male: look("jebba_white"), female: look("dress_cream") } };

export const find = (list, id) => list.find(x => x.id === id) || null;
export const outfitOf = (ch, id) => find(OUTFITS[ch], id);
