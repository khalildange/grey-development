/**
 * The six GREY developments: one typed source for the home page cards and the
 * detail pages. `./build.sh` runs this file with Node (22.18 or later, which
 * strips the types itself) and build_pages.py writes the pages from it.
 *
 * Rules for this file
 *  - Only what GREY has published: the brochures in assets/brochures, the cards,
 *    the Invest page. Comments and `source` fields say where a fact comes from.
 *  - A fact we do not have is left out, never estimated. Every such field is
 *    optional, and the page falls back to "On application" or "On request".
 *  - Search for "TODO: Confirm with GREY sales team" for the gaps to fill.
 */

/* ---------------------------------------------------------------- types */

export type Status = 'selling' | 'completed' | 'coming';
export type Availability = 'available' | 'limited' | 'sold-out' | 'coming-soon';

/** [x0, y0, x1, y1] as fractions of the brochure page, from its top left. */
export type Crop = readonly [number, number, number, number];

/** An image exported from a brochure page by `./build.sh render`. */
export interface BrochureImage {
  /** File name without extension, inside assets/projects/<slug>/. */
  file: string;
  page: number;
  caption: string;
  crop?: Crop;
  /** Tighten the crop to the drawing inside it. */
  trim?: boolean;
  /** Pixel width of the export. Default 1600. */
  width?: number;
  /** Dark drawings sit on slate, paper drawings on stone. */
  tone?: 'paper' | 'dark';
  /** "photo" only for real site photography. Default "impression". */
  kind?: 'impression' | 'photo' | 'drawing';
}

/** [room, area or note], as printed in the brochure. */
export type Room = readonly [string, string];

export interface FloorPlanLevel {
  name: string;
  /** Where the schedule comes from, e.g. "Brochure p. 8". */
  source?: string;
  rooms: readonly Room[];
  /** Left out when no drawing exists: the page shows the blueprint placeholder. */
  plan?: BrochureImage;
}

export interface UnitCounts {
  beds?: number;
  baths?: number;
  bq?: number;
  parking?: number;
  living?: number;
}

export interface UnitTypology {
  id: string;
  name: string;
  /** Size line exactly as published. */
  size: string;
  /** Total area alone. Left out where the brochure does not state one. */
  area?: string;
  summary: string;
  highlights: readonly string[];
  counts: UnitCounts;
  levels: readonly FloorPlanLevel[];
  /** Left out: the badge follows the status of the development. */
  availability?: Availability;
  /** Official price in naira. Left out: "Price on application". */
  priceNgn?: number;
}

export interface FinishRow {
  component: string;
  /** Left out: the page shows "On application". */
  standard?: string;
  source?: string;
  tier?: 'standard' | 'upgrade';
}

export interface FinishCategory {
  id: string;
  title: string;
  rows: readonly FinishRow[];
}

export interface PaymentStage {
  label: string;
  /** Months after subscription. */
  month: number;
  percent: number;
}

export interface PaymentPreset {
  id: string;
  label: string;
  depositPercent: number;
  months: number;
}

export interface PaymentConfig {
  /** The plan printed in the brochure, where there is one. */
  published?: { title: string; stages: readonly PaymentStage[] };
  /** Discount for paying in full. Left out: none is shown. */
  outrightDiscountPercent?: number;
  /** Illustrative shapes a visitor can try. They are not offers. */
  presets: readonly PaymentPreset[];
  /** Illustrative build stages, sharing whatever the deposit leaves. */
  milestones: readonly { label: string; weight: number }[];
  /** Round figure the estimator starts from. It is not a price. */
  sampleTotalNgn: number;
  fx: { ngnPerUsd: number; source: string };
}

export interface GeoPoint {
  label: string;
  /** Says what the point is: a city reference, or the site itself. */
  note: string;
  mapsQuery: string;
}

export interface FactSheet {
  title?: string;
  totalUnits?: string;
  security?: string;
  utilities?: string;
  parking?: string;
}

export interface Development {
  slug: string;
  name: string;
  status: Status;
  /** 0 planning, 1 superstructure, 2 roofing, 3 finishing, 5 delivered. */
  stage: 0 | 1 | 2 | 3 | 4 | 5;
  stageLabel?: string;
  /** "APR 2027", or a word. A month that has passed shows as "Schedule on request". */
  target: string;
  /** Used by the home page filter markup. */
  district: string;
  location: string;
  address: string;
  typology: string;
  floorArea?: string;
  /** Spec line on the home page card, after the location. */
  cardSpec: readonly string[];
  /** One-sentence positioning, on the card and in the hero. */
  intro: string;
  /** Home page card and link previews. */
  cover: { src: string; srcLarge?: string; alt: string; kind?: 'impression' | 'photo'; focus?: string };
  /** Full-bleed image on the detail page. Left out: the cover is used. */
  hero?: { src: string; srcLarge: string; alt: string; kind: 'impression' | 'photo'; focus?: string };
  brochure?: string;
  /** Heading of the Overview section. Each development has its own, drawn from its narrative. */
  overviewTitle: string;
  narrative: readonly string[];
  facts: FactSheet;
  features: readonly string[];
  travel: readonly Room[];
  /** Places the brochure names without a drive time. */
  nearby?: readonly string[];
  geo: GeoPoint;
  map?: BrochureImage;
  units: readonly UnitTypology[];
  /** Site layout, offered beside the floor levels of every unit. */
  sitePlan?: FloorPlanLevel;
  finishes: readonly FinishCategory[];
  payment: PaymentConfig;
  gallery: readonly BrochureImage[];
}

/* -------------------------------------------------------- shared pieces */

// Wording from the Invest page. No title document is named in any brochure.
// TODO: Confirm with GREY sales team - title held (C of O, R of O, building approval) per development.
const TITLE_ON_INSPECTION = 'Available for review on inspection';
// TODO: Confirm with GREY sales team - number of homes per development.
const UNITS_ON_ENQUIRY = 'Confirmed on enquiry';

const PRESETS: readonly PaymentPreset[] = [
  { id: 'outright', label: 'Outright', depositPercent: 100, months: 0 },
  { id: 'milestone', label: '12-month milestone', depositPercent: 30, months: 12 },
  { id: 'construction', label: '18–24 month construction', depositPercent: 20, months: 24 },
];

/** Payment terms shared by every development; the published plan is passed in. */
const payment = (published?: PaymentConfig['published']): PaymentConfig => ({
  published,
  // outrightDiscountPercent: TODO: Confirm with GREY sales team - no discount is published, so none is shown.
  presets: PRESETS,
  // TODO: Confirm with GREY sales team - stages and shares are illustrative, not GREY terms.
  milestones: [
    { label: 'Substructure', weight: 2 },
    { label: 'Superstructure', weight: 2 },
    { label: 'Finishes', weight: 2 },
    { label: 'Handover', weight: 1 },
  ],
  // TODO: Confirm with GREY sales team - a round number for the arithmetic only. Replace by setting priceNgn on each unit.
  sampleTotalNgn: 100_000_000,
  // TODO: Confirm with GREY sales team - the rate GREY quotes at. Reference: CBN central rate, 10 December 2026.
  fx: { ngnPerUsd: 1395, source: 'CBN central rate, 10 Dec 2026' },
});

/** The components every schedule covers, so the six pages read the same way. */
const SCHEDULE = [
  { id: 'structure', title: 'Structure & Envelope', components: ['Structural frame', 'External walls & façade', 'Roof', 'Windows & glazing', 'Entrance & internal doors'] },
  { id: 'surfaces', title: 'Flooring & Wall Finishes', components: ['Living & dining floors', 'Bedroom floors', 'Bathroom floors & walls', 'Internal walls & ceilings', 'Staircase'] },
  { id: 'kitchen', title: 'Kitchen & Cabinetry', components: ['Kitchen layout', 'Cabinetry', 'Worktops & splashback', 'Appliances', 'Wardrobes & closets'] },
  { id: 'sanitary', title: 'Sanitaryware & Plumbing', components: ['Bathroom provision', 'WCs & basins', 'Baths & showers', 'Taps & mixers', 'Water supply'] },
  { id: 'services', title: 'Electrical, MEP & Smart Readiness', components: ['Power', 'Gas', 'Home automation', 'Intercom', 'Data', 'Cooling'] },
  { id: 'estate', title: 'Estate & External Works', components: ['Security', 'Roads & parking', 'Landscaping', 'Amenities', 'Estate management'] },
] as const;

type Component = (typeof SCHEDULE)[number]['components'][number];
type Known = Partial<Record<Component, Omit<FinishRow, 'component'>>>;

// TODO: Confirm with GREY sales team - every row without a `standard` needs the specified material
// and brand tier, and `tier: 'standard' | 'upgrade'` where a choice is offered.
const finishes = (known: Known): FinishCategory[] =>
  SCHEDULE.map(({ id, title, components }) => ({
    id,
    title,
    rows: components.map((component: Component) => ({ component, ...known[component] })),
  }));

const B = 'Brochure';
/** Services listed word for word in the four Katampe brochures. */
const KATAMPE_SERVICES: Known = {
  Power: { standard: 'Central power with standby generator', source: B },
  Gas: { standard: 'Central gas system', source: B },
  'Water supply': { standard: 'Central water supply', source: B },
  'Home automation': { standard: 'Included', source: B },
  Intercom: { standard: 'Included', source: B },
  Data: { standard: 'Fibre-optic connectivity', source: B },
  Security: { standard: 'CCTV surveillance and 24/7 security personnel', source: B },
  'Estate management': { standard: 'Managed common areas', source: B },
};

// Point already published in the site footer. It marks the city, not a plot.
// TODO: Confirm with GREY sales team - surveyed coordinates of each site.
const abuja = (mapsQuery: string): GeoPoint => ({
  label: '9.07°N 7.48°E',
  note: 'Abuja city reference. Ask us for the exact site pin.',
  mapsQuery,
});

/** Drawing area of the Katampe brochures: everything right of the schedule. */
const DRAWING: Crop = [0.35, 0.1, 0.985, 0.96];
/** Katampe gallery pages, without the caption strip and the printed label. */
const RENDER: Crop = [0, 0, 1, 0.8];

/** Aerial photograph on the location page. Keeps the imagery credit printed at its foot. */
const AERIAL: Crop = [0.4465, 0, 1, 1];

const plan = (page: number, caption: string, width = 1100): BrochureImage => ({
  file: `plan-p${String(page).padStart(2, '0')}`, page, caption, crop: DRAWING, trim: true, width, kind: 'drawing', tone: 'paper',
});
const shot = (page: number, caption: string, crop: Crop = RENDER, part = ''): BrochureImage => ({
  file: `gall-p${String(page).padStart(2, '0')}${part}`, page, caption, crop,
});

/* ---------------------------------------------------------- developments */

/** In the order of the home page; the hero index (01 / 06) and the next-development bar follow it. */
export const DEVELOPMENTS: readonly Development[] = [
  {
    slug: 'eden-ii',
    name: 'The Eden II',
    status: 'selling',
    stage: 2,
    target: 'APR 2027',
    district: 'katampe',
    location: 'Katampe, Abuja',
    address: 'Katampe District, Abuja — Iduriaseobo Igba Ave',
    typology: '4-bed terraces and flats',
    floorArea: '280 m² per terrace',
    cardSpec: ['4-bed terrace', '280 m²', 'flats'],
    intro: 'A contemporary residential development continuing the EDEN line — refined living, built to the GREY standard.',
    cover: {
      src: 'assets/projects/view-eden-ii-1100.webp', srcLarge: 'assets/projects/view-eden-ii-2000.webp',
      alt: "The Eden II — front elevation of the terrace homes, Katampe, Abuja. Artist's impression.", kind: 'impression',
    },
    hero: {
      src: 'assets/projects/hero-eden-ii-1100.webp', srcLarge: 'assets/projects/hero-eden-ii-2000.webp',
      alt: "The Eden II — the terraces and the block of flats seen from the estate road, Katampe, Abuja. Artist's impression.",
      kind: 'impression', focus: '60% 40%',
    },
    brochure: 'assets/brochures/eden-ii-brochure.pdf',
    overviewTitle: 'Terraces and flats behind one gate.',
    narrative: [
      'The Eden II puts two kinds of home on one estate in Katampe: a row of four-bedroom terraces and a block of flats, sharing the same gate, green area and gym.',
      'Each terrace is a house in three layers. The ground floor is for company, with a 42 m² living and dining area and the kitchen, store and BQ behind it. The first floor opens into a 32 m² mini lounge between two bedrooms. The master’s suite is at the top, with its own closet, safe and balcony.',
      'We specify for the second owner, the person who buys the home from you. That is why power, water, gas and security are run centrally and the common areas are managed: the estate keeps working after the first residents move on.',
    ],
    facts: {
      title: TITLE_ON_INSPECTION, totalUnits: UNITS_ON_ENQUIRY,
      security: 'CCTV, 24/7 security personnel and intercom',
      utilities: 'Central power and water, standby generator, central gas',
      // parking: TODO: Confirm with GREY sales team - bays per terrace and per flat.
    },
    features: ['Standby generator', 'CCTV surveillance & security', 'Central gas system', 'Home automation', 'Intercom', 'Fibre-optic connectivity', '24/7 security personnel', 'Central power & water', 'Managed common areas', 'Green area for relaxation', 'Gym'],
    travel: [['Minister’s Hill', '3 min'], ['Maitama District', '5 min']],
    geo: abuja('Katampe, Abuja, Nigeria'),
    map: { file: 'map-p04', page: 4, caption: 'Location', crop: AERIAL },
    units: [
      {
        id: 'terrace', name: '4-Bed Terrace', size: '280 m² total area', area: '280 m²',
        summary: 'Four spacious bedrooms, all en-suite, over three floors, with two living rooms, a lounge and a servant’s quarters.',
        highlights: ['4 bedrooms, all en-suite', '2 living rooms and a lounge', 'Servant’s quarters', 'Gym and green relaxation area on the estate'],
        counts: { beds: 4, baths: 4, bq: 1, living: 3 },
        // availability, priceNgn: TODO: Confirm with GREY sales team
        levels: [
          { name: 'Ground Floor', source: 'Brochure p. 8', plan: plan(8, 'Terrace, ground floor', 1000), rooms: [['Living & Dining', '42 m²'], ['Kitchen', '14 m²'], ['BQ', '7 m²'], ['Visitor’s Toilet', '3 m²'], ['Bath / WC', '2 m²'], ['Store', '2 m²']] },
          { name: 'First Floor', source: 'Brochure p. 9', plan: plan(9, 'Terrace, first floor', 1000), rooms: [['Mini Lounge', '32 m²'], ['Bedroom', '19 m²'], ['Bedroom', '16 m²'], ['Bath / WC', '9 m²'], ['Closet', '8 m²'], ['Bath / WC', '6 m²'], ['Balcony', '4 m²']] },
          { name: 'Second Floor', source: 'Brochure p. 10', plan: plan(10, 'Terrace, second floor', 1000), rooms: [['Master’s Suite', '30 m²'], ['Bedroom', '21 m²'], ['Stairhall', '13 m²'], ['Closet', '11 m²'], ['Bath / WC', '8 m²'], ['Balcony', '4 m²'], ['Safe', '1 m²']] },
        ],
      },
      {
        id: 'flats', name: 'Block of Flats', size: 'Flats within the estate',
        // area: TODO: Confirm with GREY sales team - total area of each flat type.
        summary: 'A block of flats within the estate, sharing the same amenities, security and management.',
        highlights: ['Own living & dining area, kitchen and balcony', 'Shared lobby and stairhall'],
        counts: { beds: 3, baths: 3, living: 1 },   // counted on the drawing, brochure p. 11
        // availability, priceNgn: TODO: Confirm with GREY sales team
        levels: [
          { name: 'Per flat', source: 'Brochure p. 11', plan: plan(11, 'Block of flats', 1600), rooms: [['Living & Dining', '47–65 m²'], ['Bedrooms', '17–26 m²'], ['Kitchen', '12 m²'], ['Shared Stairhall', '20 m²']] },
        ],
      },
    ],
    finishes: finishes({
      ...KATAMPE_SERVICES,
      'Kitchen layout': { standard: '14 m² kitchen with separate store in the terraces, 12 m² in the flats', source: 'Drawings pp. 8, 11' },
      'Wardrobes & closets': { standard: 'Walk-in closets of 8 and 11 m² in the terraces', source: 'Drawings pp. 9–10' },
      'Bathroom provision': { standard: 'Every terrace bedroom en-suite, with a visitor’s toilet', source: B },
      Landscaping: { standard: 'Green area for relaxation', source: B },
      Amenities: { standard: 'Gym', source: B },
    }),
    payment: payment({
      title: '18-month payment plan',
      stages: [{ label: 'Upon subscription', month: 0, percent: 40 }, { label: 'After 6 months', month: 6, percent: 20 }, { label: 'After 9 months', month: 9, percent: 20 }, { label: 'After 18 months', month: 18, percent: 20 }],
    }),
    gallery: [
      shot(12, 'The terraces'), shot(13, 'The courtyard'), shot(14, 'Block of flats'), shot(15, 'Living room'),
      shot(16, 'Kitchen', [0, 0, 0.494, 0.8], 'a'), shot(16, 'Dining area', [0.506, 0, 0.99, 0.8], 'b'), shot(17, 'Bedroom'),
    ],
  },
  {
    slug: 'shafas-residences',
    name: "Shafa's Residences",
    status: 'selling',
    stage: 3,
    target: 'FEB 2027',
    district: 'katampe',
    location: 'Katampe, Abuja',
    address: 'Katampe District, Abuja — 5 min Maitama, 10 min CBD',
    typology: '4-bed terraces and 3-bed flats',
    floorArea: '≈169 to ≈267 m²',
    cardSpec: ['4-bed terrace ≈267 m²', '3-bed flat ≈169 m²'],
    intro: 'An exclusive residential development of considered terraces and flats, minutes from Maitama.',
    cover: {
      src: 'assets/projects/view-shafas-1100.webp', srcLarge: 'assets/projects/view-shafas-2000.webp',
      alt: "Shafa's Residences — the terraces, Katampe, Abuja. Artist's impression.", kind: 'impression',
    },
    hero: {
      src: 'assets/projects/hero-shafas-1100.webp', srcLarge: 'assets/projects/hero-shafas-2000.webp',
      alt: "Shafa's Residences — the terraces from the estate entrance, Katampe, Abuja. Artist's impression.",
      kind: 'impression', focus: '50% 45%',
    },
    brochure: 'assets/brochures/shafas-residences-brochure.pdf',
    overviewTitle: 'An L of homes around one court.',
    narrative: [
      'Shafa’s Residences is drawn as an L. The homes follow the west and south sides of the plot and face a shared court to the north, so parking, planting and front doors look onto one space.',
      'The terraces climb through three floors, each upper level with its own lounge, so a large family has somewhere to gather without coming downstairs. The flats repeat one generous single-level plan from the ground to the second floor: a 42 m² living and dining area, a separate lounge and three bedrooms, each with a bath.',
      'We specify for the second owner, the person who buys the home from you. Centralised power and water, round-the-clock security and managed shared spaces serve that household as well as the first.',
    ],
    facts: {
      title: TITLE_ON_INSPECTION, totalUnits: UNITS_ON_ENQUIRY,
      security: 'CCTV, round-the-clock security and intercom',
      utilities: 'Centralised power and water, standby generator, central gas',
      parking: 'Shared parking court on the site plan',   // brochure p. 6. TODO: Confirm with GREY sales team - bays per home.
    },
    features: ['Standby generator', 'CCTV surveillance & security', 'Central gas system', 'Home automation', 'Intercom', 'Fibre-optic connectivity', 'Round-the-clock professional security', 'Centralised power & water supply', 'Managed shared spaces'],
    travel: [['Maitama District', '5 min'], ['Central Business District', '10 min']],
    geo: abuja('Katampe, Abuja, Nigeria'),
    map: { file: 'map-p04', page: 4, caption: 'Location', crop: AERIAL },
    sitePlan: { name: 'Site Plan', source: 'Brochure p. 6', rooms: [], plan: plan(6, 'Site plan', 1600) },
    units: [
      {
        id: 'terrace', name: '4-Bed Terrace', size: '≈267 m² / ≈2,874 sq ft', area: '≈267 m²',
        summary: 'Four bedrooms plus BQ and ante room, arranged over ground, first and second floors.',
        highlights: ['4 bedrooms, each with its own bath', 'Private balconies', 'Lounge on each upper floor', 'BQ & visitor’s toilet'],
        counts: { beds: 4, baths: 4, bq: 1, living: 3 },
        // availability, priceNgn: TODO: Confirm with GREY sales team
        levels: [
          { name: 'Ground Floor', source: 'Brochure p. 8', plan: plan(8, 'Terrace, ground floor', 1000), rooms: [['Living & Dining', '37 m²'], ['BQ', '11 m²'], ['Kitchen', '11 m²'], ['Ante Room', '11 m²'], ['Stairhall', '8 m²'], ['WC', '2 m²'], ['Visitor’s Toilet', '2 m²']] },
          { name: 'First Floor', source: 'Brochure p. 9', plan: plan(9, 'Terrace, first floor', 1000), rooms: [['Bedroom', '37 m²'], ['Bedroom', '23 m²'], ['Stairhall / Lounge', '20 m²'], ['Bath / WC', '5 m²'], ['Bath / WC', '5 m²'], ['Balcony', '3 m²']] },
          { name: 'Second Floor', source: 'Brochure p. 10', plan: plan(10, 'Terrace, second floor', 1000), rooms: [['Master Bedroom', '37 m²'], ['Bedroom', '23 m²'], ['Stairhall', '11 m²'], ['Lounge', '8 m²'], ['Bath / WC', '5 m²'], ['Bath / WC', '5 m²'], ['Balcony', '3 m²']] },
        ],
      },
      {
        id: 'flat', name: '3-Bed Flat', size: '≈169 m² / ≈1,819 sq ft', area: '≈169 m²',
        summary: 'Three-bedroom single-level flat, repeated from ground to second floor, with a lounge and a visitor’s toilet off the entrance.',
        highlights: ['3 bedrooms, each with its own bath', '42 m² living & dining area', 'Separate lounge', 'Store, entrance lobby & visitor’s toilet'],
        counts: { beds: 3, baths: 3, living: 2 },
        // availability, priceNgn: TODO: Confirm with GREY sales team
        levels: [
          { name: 'Per flat', source: 'Brochure p. 11', plan: plan(11, 'Flats, ground to second floor', 1100), rooms: [['Living & Dining', '42 m²'], ['Bedroom', '24 m²'], ['Lounge', '23 m²'], ['Bedroom', '22 m²'], ['Bedroom', '18 m²'], ['Kitchen', '13 m²'], ['Stairhall', '13 m²'], ['Bath / WC (×3)', '3 m² each'], ['Entrance', '2 m²'], ['Visitor’s Toilet', '2 m²'], ['Store', '1 m²']] },
        ],
      },
    ],
    finishes: finishes({
      ...KATAMPE_SERVICES,
      Power: { standard: 'Centralised power with standby generator', source: B },
      'Water supply': { standard: 'Centralised water supply', source: B },
      Security: { standard: 'CCTV surveillance and round-the-clock professional security', source: B },
      'Estate management': { standard: 'Managed shared spaces', source: B },
      'Kitchen layout': { standard: '11 m² in the terraces, 13 m² with a store in the flats', source: 'Drawings pp. 8, 11' },
      'Bathroom provision': { standard: 'Every bedroom with its own bath, and a visitor’s toilet', source: B },
      'Roads & parking': { standard: 'Parking around a central court', source: 'Site plan p. 6' },
    }),
    payment: payment(),   // No plan in the brochure. TODO: Confirm with GREY sales team
    gallery: [
      shot(12, 'The estate'), shot(13, 'The terraces'), shot(14, 'Living room'), shot(15, 'Living room'),
      shot(16, 'Lounge', [0, 0, 0.494, 0.8], 'a'), shot(16, 'Kitchen', [0.506, 0, 1, 0.8], 'b'), shot(17, 'Bedroom'), shot(18, 'Living room'),
    ],
  },
  {
    slug: 'amrahs-villas',
    name: "Amrah's Villas",
    status: 'selling',
    stage: 2,
    target: 'OCT 2026',   // Passed, so the page says "Schedule on request". TODO: Confirm with GREY sales team
    district: 'katampe',
    location: 'Katampe, Abuja',
    address: 'Katampe, Abuja — 3 min Maitama, 5 min CBD',
    typology: '4-bed semi-detached duplexes',
    // floorArea: TODO: Confirm with GREY sales team - the brochure gives room areas but no total.
    cardSpec: ['4-bed semi-detached duplex'],
    intro: 'A collection of semi-detached duplex residences in Katampe — fully serviced with power, water, gas and home automation.',
    cover: {
      src: 'assets/projects/view-amrahs-villas-1100.webp', srcLarge: 'assets/projects/view-amrahs-villas-2000.webp',
      alt: "Amrah's Villas — front elevation of the semi-detached duplexes, Katampe, Abuja. Artist's impression.", kind: 'impression',
    },
    hero: {
      src: 'assets/projects/view-amrahs-villas-1100.webp', srcLarge: 'assets/projects/view-amrahs-villas-2000.webp',
      alt: "Amrah's Villas — front elevation of the semi-detached duplexes, Katampe, Abuja. Artist's impression.",
      kind: 'impression', focus: '86% 50%',   // phones crop to the lit balconies, not the blank centre wall
    },
    brochure: 'assets/brochures/amrahs-villas-brochure.pdf',
    overviewTitle: 'One half of a mirrored pair.',
    narrative: [
      'Each villa is one half of a mirrored pair, with a front door, forecourt and staircase of its own.',
      'The two upper floors are equals. Each has a 34 m² master bedroom with a 19 m² walk-in closet and a 16 m² balcony, and a madam’s bedroom beside it. Two generations can share the house without sharing a floor. Downstairs, an ante-room receives guests before they reach the 44 m² living room.',
      'We specify for the second owner, the person who buys the home from you. The villas are fully serviced, with power, water, gas and security run for the whole development, so the next household inherits it all in place.',
    ],
    facts: {
      title: TITLE_ON_INSPECTION, totalUnits: UNITS_ON_ENQUIRY,
      security: 'CCTV, 24/7 security personnel and intercom',
      utilities: 'Central power and water, standby generator, central gas',
      parking: 'Forecourt parking drawn for 2 cars',   // brochure p. 7. TODO: Confirm with GREY sales team
    },
    features: ['Standby generator', 'CCTV surveillance & security', 'Central gas system', 'Home automation', 'Intercom', 'Fibre-optic connectivity', '24/7 security personnel', 'Central power & water', 'Managed common areas'],
    travel: [['Maitama District', '3 min'], ['Central Business District', '5 min']],
    geo: abuja('Katampe, Abuja, Nigeria'),
    map: { file: 'map-p04', page: 4, caption: 'Location', crop: AERIAL },
    units: [
      {
        id: 'duplex', name: '4-Bed Semi-Detached Duplex', size: '4 bedrooms over two upper floors',
        summary: 'A semi-detached duplex with a master and a madam’s bedroom on each of the two upper floors.',
        highlights: ['Master bedroom with walk-in closet on each upper floor', 'Madam’s bedroom on each upper floor', 'Living room, ante-room & kitchen', 'BQ and store'],
        counts: { beds: 4, baths: 4, bq: 1, parking: 2, living: 1 },
        // area, availability, priceNgn: TODO: Confirm with GREY sales team
        levels: [
          { name: 'Ground Floor', source: 'Brochure p. 7', plan: plan(7, 'Ground floor, both homes of the pair', 1600), rooms: [['Living Room', '44 m²'], ['Kitchen', '17 m²'], ['Ante-room', '11 m²'], ['BQ', '8 m²'], ['Store', '2 m²']] },
          { name: 'First Floor', source: 'Brochure p. 8', plan: plan(8, 'First floor, both homes of the pair', 1600), rooms: [['Master Bedroom', '34 m²'], ['Madam’s Bedroom', '22 m²'], ['Walk-in Closet', '19 m²'], ['Master Balcony', '16 m²'], ['W/C (master)', '10 m²'], ['W/C', '6 m²'], ['Balcony', '5 m²']] },
          { name: 'Pent Floor', source: 'Brochure p. 9', plan: plan(9, 'Pent floor, both homes of the pair', 1600), rooms: [['Master Bedroom', '34 m²'], ['Madam’s Bedroom', '22 m²'], ['Walk-in Closet', '19 m²'], ['Master Balcony', '16 m²'], ['W/C (master)', '10 m²'], ['W/C', '6 m²'], ['Balcony', '5 m²']] },
        ],
      },
    ],
    finishes: finishes({
      ...KATAMPE_SERVICES,
      'Kitchen layout': { standard: '17 m² kitchen with separate store', source: 'Drawing p. 7' },
      'Wardrobes & closets': { standard: '19 m² walk-in closet on each upper floor', source: 'Drawings pp. 8–9' },
      'Bathroom provision': { standard: '10 m² master bathroom and a second W/C on each upper floor', source: 'Drawings pp. 8–9' },
      'Roads & parking': { standard: 'Forecourt parking at each home', source: 'Drawing p. 7' },
    }),
    payment: payment({
      title: '12-month payment plan',
      stages: [{ label: 'Upon subscription', month: 0, percent: 40 }, { label: 'After 6 months', month: 6, percent: 30 }, { label: 'After 9 months', month: 9, percent: 30 }],
    }),
    gallery: [shot(10, 'Front elevation'), shot(11, 'The villas'), shot(12, 'Corner view'), shot(13, 'The balconies')],
  },
  {
    slug: 'grey-oasis',
    name: 'Grey Oasis',
    status: 'coming',
    stage: 0,
    target: 'PLANNING',
    district: 'kaduna',
    location: 'Kaduna, Nigeria',
    address: 'Gobir Road, Unguwan Rimi GRA, Kaduna',
    typology: '4-bed townhouses',
    // floorArea: TODO: Confirm with GREY sales team - the brochure gives room areas but no total.
    cardSpec: ['4-bed townhouse'],
    intro: 'A collection of luxury townhouses in Kaduna — exclusive living, timeless value.',
    cover: {
      src: 'assets/projects/hero-grey-oasis-1100.webp', srcLarge: 'assets/projects/hero-grey-oasis-2000.webp',
      alt: "Grey Oasis — luxury townhouses at night, Unguwan Rimi GRA, Kaduna. Artist's impression.", kind: 'impression',
    },
    brochure: 'assets/brochures/grey-oasis-brochure.pdf',
    overviewTitle: 'Rows of townhouses, palms at every frontage.',
    narrative: [
      'Grey Oasis is laid out in rows, with wide internal driveways between them and palms along every frontage. Cars park at the front door of each home, off the driveway.',
      'The townhouse keeps to two floors. There is a bedroom on the ground floor for a parent or a guest, a 46 m² living and dining room, and parking for three cars at the door. Upstairs, a family living room sits between two bedrooms and the master, which has a 7 m² bathroom of its own.',
      'We specify for the second owner, the person who buys the home from you. Here that starts with the estate: a private gate, wide driveways and green space that every household shares.',
    ],
    facts: {
      title: TITLE_ON_INSPECTION, totalUnits: UNITS_ON_ENQUIRY,
      security: 'Private, secure gated estate',
      // utilities: TODO: Confirm with GREY sales team - the brochure does not cover power or water.
      parking: '3 cars at each home',
    },
    features: ['Private, secure gated estate', 'Landscaped green spaces', 'Ample parking', 'Wide internal driveways'],
    travel: [['Kaduna Polo Club', '8 min · 3.1 km'], ['Ahmadu Bello Way', '6 min · 6.5 km'], ['Murtala Square', '10 min · 5.3 km'], ['Train station', '12 min · 7.6 km'], ['Kaduna Airport', '20 min · 23.8 km']],
    nearby: ['Babylon Hotel', 'Redeemer’s International School Province 1', 'Degel Rd 2 Junction', 'JJ Da Abdul'],
    geo: {
      label: '10.52°N 7.44°E',   // Kaduna city, general reference. TODO: Confirm with GREY sales team
      note: 'Kaduna city reference. Ask us for the exact site pin.',
      mapsQuery: 'Gobir Road, Unguwan Rimi, Kaduna, Nigeria',
    },
    sitePlan: { name: 'Site Layout', source: 'Brochure p. 4', rooms: [], plan: { file: 'plan-p04', page: 4, caption: 'Site layout', crop: [0.435, 0.188, 1, 0.82], width: 1600, kind: 'drawing', tone: 'dark' } },
    units: [
      {
        id: 'townhouse', name: '4-Bed Townhouse', size: '4 bedrooms over two floors',
        summary: 'A modern townhouse with a ground-floor bedroom, three bedrooms and a family living room upstairs.',
        highlights: ['Master bedroom with its own bathroom', 'Ground-floor bedroom', 'Family living room on the first floor', 'Parking for 3 cars'],
        counts: { beds: 4, baths: 4, parking: 3, living: 2 },
        // area, priceNgn: TODO: Confirm with GREY sales team
        levels: [
          { name: 'Ground Floor', source: 'Brochure p. 7', plan: { file: 'plan-p07', page: 7, caption: 'Ground floor', crop: [0.5, 0.14, 0.95, 0.9], trim: true, width: 1000, kind: 'drawing', tone: 'dark' }, rooms: [['Living Room', '46 m²'], ['Kitchen', '15 m²'], ['Bedroom 1', '12 m²'], ['Visitor Toilet', '3 m²'], ['W/C', '2 m²'], ['Store', '2 m²'], ['Parking', '3 cars']] },
          { name: 'First Floor', source: 'Brochure p. 8', plan: { file: 'plan-p08', page: 8, caption: 'First floor', crop: [0.5, 0.14, 0.95, 0.9], trim: true, width: 1000, kind: 'drawing', tone: 'dark' }, rooms: [['Master Bedroom', '27 m²'], ['Bedroom 2', '16 m²'], ['Bedroom 3', '16 m²'], ['Family Living Room', '16 m²'], ['Master Bathroom', '7 m²'], ['W/C (×2)', '3 m² each']] },
        ],
      },
    ],
    // The brochure describes its renders and adds that finishes are illustrative; the page repeats that note.
    finishes: finishes({
      'External walls & façade': { standard: 'Recessed balconies and warm façade lighting', source: 'As rendered, p. 5' },
      'Bathroom floors & walls': { standard: 'Stone walls in the master bathroom', source: 'As rendered, p. 13' },
      'Internal walls & ceilings': { standard: 'Layered lighting and stone texture', source: 'As rendered, p. 9' },
      'Kitchen layout': { standard: '15 m² kitchen with island and separate store', source: 'Drawing p. 7, render p. 11' },
      Cabinetry: { standard: 'Wood-grain cabinetry', source: 'As rendered, p. 11' },
      'Worktops & splashback': { standard: 'Marble island', source: 'As rendered, p. 11' },
      Appliances: { standard: 'Dark appliances', source: 'As rendered, p. 11' },
      'Bathroom provision': { standard: 'Four bathrooms and a visitor toilet', source: 'Drawings pp. 7–8' },
      'WCs & basins': { standard: 'Double basins with under-vanity lighting', source: 'As rendered, p. 13' },
      'Baths & showers': { standard: 'Freestanding bath and glass shower', source: 'As rendered, p. 13' },
      Security: { standard: 'Private, secure gated estate', source: B },
      'Roads & parking': { standard: 'Wide internal driveways, 3 cars at each home', source: B },
      Landscaping: { standard: 'Landscaped green spaces with palms', source: B },
    }),
    payment: payment({
      title: 'Staged payment plan',
      stages: [{ label: 'Initial deposit', month: 0, percent: 50 }, { label: 'After 6 months', month: 6, percent: 20 }, { label: 'After 12 months', month: 12, percent: 20 }, { label: 'After 18 months', month: 18, percent: 10 }],
    }),
    gallery: [
      shot(6, 'The row by day', [0, 0.4, 0.94, 0.735], 'b'), shot(5, 'Exterior at night', [0, 0, 1, 0.565]), shot(6, 'Front elevation', [0, 0, 1, 0.385], 'a'),
      shot(9, 'Living room', [0, 0, 1, 0.565]), shot(10, 'Family living room', [0, 0, 1, 0.565]), shot(11, 'Kitchen', [0, 0, 1, 0.565]),
      shot(12, 'Master bedroom', [0, 0, 1, 0.565]), shot(13, 'Master bathroom', [0, 0, 1, 0.565]),
    ],
  },
  {
    // Everything below beyond the card comes from the Grey Altura brochure, whose pages are
    // pictures: the text was read from them by eye.
    slug: 'grey-altura',
    name: 'Grey Altura',
    status: 'selling',
    stage: 0,
    stageLabel: 'Off-plan',
    target: 'ON REQUEST',
    district: 'mabushi',
    location: 'Mabushi, Abuja',
    address: 'Ahmadu Bello Way, Mabushi, Abuja',
    typology: '4-bed apartments and a 5-bed penthouse',
    // floorArea: TODO: Confirm with GREY sales team - the brochure states no areas.
    cardSpec: ['4-bed apartments', '5-bed penthouse'],
    intro: 'A contemporary residential development in the heart of Mabushi — elevated living, built to the GREY standard.',
    // The card shows the same dusk elevation as the detail page, not the brochure cover.
    cover: {
      src: 'assets/projects/hero-grey-altura-1100.webp', srcLarge: 'assets/projects/hero-grey-altura-2000.webp',
      alt: "Grey Altura — side elevation at dusk, with curved balconies and the entrance gate, Mabushi, Abuja. Artist's impression.",
      kind: 'impression', focus: '70% 35%',
    },
    hero: {
      src: 'assets/projects/hero-grey-altura-1100.webp', srcLarge: 'assets/projects/hero-grey-altura-2000.webp',
      alt: "Grey Altura — side elevation at dusk, with curved balconies and the entrance gate, Mabushi, Abuja. Artist's impression.",
      kind: 'impression', focus: '70% 35%',
    },
    brochure: 'assets/brochures/grey-altura-brochure.pdf',
    overviewTitle: 'Deep overhangs, glass to the floor.',
    narrative: [
      'Grey Altura is a building of apartments off Ahmadu Bello Way. Curved roof lines and deep overhangs shade the glass behind them, so the rooms can have floor-to-ceiling windows.',
      'From the first to the sixth floor, two four-bedroom apartments share each landing, one on either side of the lift and stair. Every bedroom is en-suite, and a private living room is set apart from the main living and dining space. The penthouse takes a whole floor, with five bedrooms and its own gym.',
      'We specify for the second owner, the person who buys the home from you. At Altura that means natural stone, warm textures and finishes chosen to age well, and a concierge and wellness pavilion that belong to the building.',
    ],
    facts: {
      title: TITLE_ON_INSPECTION, totalUnits: UNITS_ON_ENQUIRY,
      security: '24-hour security and concierge',
      // utilities, parking: TODO: Confirm with GREY sales team - the brochure does not cover them.
    },
    features: ['Smart home', 'Elegant master’s suite', 'Modern façade', 'Energy efficiency', 'Skyline city views', '24-hour security', 'Private bedrooms', 'Grand living and dining', 'Swimming pool', 'Chef’s choice kitchen', 'Private balcony', 'Wellness facilities', 'Concierge'],
    travel: [['Capital Hub', '2 min'], ['Next Cash n Carry', '2 min'], ['Federal Secretariat', '5 min'], ['Wuse 2', '5 min'], ['National Hospital, Abuja', '5 min'], ['Maitama', '7 min'], ['Central Business District', '7 min']],
    geo: abuja('Ahmadu Bello Way, Mabushi, Abuja, Nigeria'),
    map: { file: 'map-p03', page: 3, caption: 'Location', crop: [0.348, 0, 1, 1] },
    units: [
      {
        id: 'apartment', name: '4-Bed Apartment', size: 'First to sixth floor',
        summary: 'Four en-suite bedrooms on one level, with a private living room set apart from the main living and dining space.',
        highlights: ['4 bedrooms, all en-suite', 'Private living room, separate and intimate', 'Spacious living and dining', 'Modern kitchen with island counter', 'Guest toilet'],
        counts: { beds: 4, baths: 4, living: 2 },
        // area, availability, priceNgn: TODO: Confirm with GREY sales team
        levels: [
          { name: 'Typical Floor', source: 'Brochure p. 11', plan: { file: 'plan-p11', page: 11, caption: 'First to sixth floor, two apartments per landing', crop: [0.17, 0.19, 0.9, 0.83], width: 1600, kind: 'drawing', tone: 'paper' }, rooms: [['Bedrooms', '4, all en-suite'], ['Living / dining', '1'], ['Private living room', '1'], ['Kitchen', 'Island counter'], ['Store', '1'], ['Guest toilet', '1'], ['Lift and stair', 'Shared']] },
        ],
      },
      {
        id: 'penthouse', name: '5-Bed Penthouse', size: 'One whole floor',
        summary: 'Five en-suite bedrooms across a full floor, with a private living room, a gym and wrap-around balconies.',
        highlights: ['5 bedrooms, all en-suite', 'Private living room, separate and intimate', 'Spacious living and dining', 'Modern kitchen with island counter', 'Gym and two closets', 'Guest toilet'],
        counts: { beds: 5, baths: 5, living: 2 },
        // area, availability, priceNgn: TODO: Confirm with GREY sales team
        levels: [
          { name: 'Penthouse Floor', source: 'Brochure p. 12', plan: { file: 'plan-p12', page: 12, caption: 'Penthouse', crop: [0.1, 0.19, 0.93, 0.88], width: 1600, kind: 'drawing', tone: 'paper' }, rooms: [['Bedrooms', '5, all en-suite'], ['Living / dining', '1'], ['Private living room', '1'], ['Kitchen', 'Island counter'], ['Gym', 'With shower room'], ['Closets', '2'], ['Store', '1'], ['Guest toilet', '1'], ['Lift and stair', 'Direct']] },
        ],
      },
    ],
    finishes: finishes({
      'External walls & façade': { standard: 'Natural stone and warm textures, with deep overhangs', source: 'Brochure p. 2' },
      Roof: { standard: 'Curved roof profile', source: 'Brochure p. 2' },
      'Windows & glazing': { standard: 'Floor-to-ceiling glazing', source: 'Brochure p. 2' },
      'Kitchen layout': { standard: 'Modern kitchen with island counter and store', source: 'Drawings pp. 11–12' },
      'Wardrobes & closets': { standard: 'Two walk-in closets in the penthouse', source: 'Drawing p. 12' },
      'Bathroom provision': { standard: 'Every bedroom en-suite, with a guest toilet', source: 'Drawings pp. 11–12' },
      'Home automation': { standard: 'Smart home', source: 'Brochure p. 4' },
      Security: { standard: '24-hour security', source: 'Brochure p. 4' },
      Landscaping: { standard: 'Green buffers for seclusion', source: 'Brochure p. 2' },
      Amenities: { standard: 'Wellness pavilion: infinity pool, pool deck lounge, gym, changing room and juice bar corner', source: 'Brochure p. 4' },
      'Estate management': { standard: 'Altura concierge', source: 'Brochure p. 20' },
    }),
    payment: payment(),   // No plan in the brochure. TODO: Confirm with GREY sales team
    gallery: [
      shot(4, 'Wellness pavilion', [0.042, 0.46, 0.822, 0.915]), shot(7, 'Rear façade', [0.28, 0.03, 0.885, 0.74]), shot(9, 'The balcony', [0.28, 0.17, 0.97, 0.97]),
      shot(14, 'Living room', [0.28, 0.02, 1, 0.82]), shot(15, 'Private lounge', [0.29, 0.02, 1, 0.8]),
      shot(19, 'Kitchen', [0.262, 0.02, 0.99, 0.82]), shot(17, 'Master suite', [0.262, 0.02, 0.985, 0.82]),
      shot(18, 'Master bathroom', [0.275, 0.02, 1, 0.8]), shot(21, 'Gym', [0.285, 0.02, 1, 0.82]),
    ],
  },
  {
    slug: 'eden-i',
    name: 'Eden I',
    status: 'completed',
    stage: 5,
    target: 'COMPLETE',
    district: 'katampe',
    location: 'Katampe, Abuja',
    address: 'Katampe, Abuja — 3 min Minister’s Hill, 5 min Maitama',
    typology: '4-bed townhomes',
    floorArea: '360 m² per home',
    cardSpec: ['4-bed townhome', '360 m²'],
    intro: 'The first in the EDEN line — a collection of four-bedroom townhomes delivered to the GREY standard.',
    cover: {
      src: 'assets/projects/view-eden-i-1100.webp', srcLarge: 'assets/projects/view-eden-i-2000.webp',
      alt: "Eden I — the terrace homes seen from the estate road, Katampe, Abuja. Artist's impression.", kind: 'impression',
    },
    brochure: 'assets/brochures/eden-i-brochure.pdf',
    overviewTitle: 'Where the EDEN line began.',
    narrative: [
      'Eden I is where the EDEN line began: a collection of four-bedroom townhomes in Katampe, complete and delivered.',
      'A small courtyard is the idea behind the plan. It is drawn at the same point on all three floors, across from the stair. Around it the house moves from a 47 m² living room at the entrance, through a family living room and mini lounge, to a 37 m² master’s suite at the top.',
      'We specify for the second owner, the person who buys the home from you, and Eden I is the development where that can be checked. Ask us to arrange a visit before you choose a home elsewhere in the collection.',
    ],
    facts: {
      title: TITLE_ON_INSPECTION, totalUnits: UNITS_ON_ENQUIRY,
      security: 'CCTV, 24/7 security personnel and intercom',
      utilities: 'Central power and water, standby generator, central gas',
      parking: 'Forecourt parking drawn for 2 cars',   // brochure p. 8. TODO: Confirm with GREY sales team
    },
    features: ['Standby generator', 'CCTV surveillance & security', 'Central gas system', 'Home automation', 'Intercom', 'Fibre-optic connectivity', '24/7 security personnel', 'Central power & water', 'Managed common areas', 'Green area for relaxation', 'Gym'],
    travel: [['Minister’s Hill', '3 min'], ['Maitama District', '5 min']],
    geo: abuja('Katampe, Abuja, Nigeria'),
    map: { file: 'map-p04', page: 4, caption: 'Location', crop: AERIAL },
    units: [
      {
        id: 'townhome', name: '4-Bed Townhome', size: '360 m² total area', area: '360 m²',
        summary: 'Four spacious bedrooms, all en-suite, over three floors, with two living rooms, a lounge and a servant’s quarters.',
        highlights: ['4 bedrooms, all en-suite', '2 living rooms and a lounge', 'Master’s suite with closet', 'Servant’s quarters'],
        counts: { beds: 4, baths: 4, bq: 1, parking: 2, living: 3 },
        // availability: TODO: Confirm with GREY sales team - whether any home is still for sale.
        levels: [
          { name: 'Ground Floor', source: 'Brochure p. 8', plan: plan(8, 'Ground floor', 1000), rooms: [['Living Room', '47 m²'], ['Kitchen', '12 m²'], ['BQ', '8 m²'], ['Courtyard', '6 m²'], ['Visitor’s Toilet', '3 m²'], ['Store', '2 m²'], ['Bath / WC', '2 m²']] },
          { name: 'First Floor', source: 'Brochure p. 9', plan: plan(9, 'First floor', 1000), rooms: [['Family Living Room', '24 m²'], ['Mini Lounge', '24 m²'], ['Bedroom', '20 m²'], ['Bedroom', '19 m²'], ['Courtyard', '6 m²'], ['Balcony', '6 m²'], ['Bath / WC', '5 m²'], ['Bath / WC', '5 m²']] },
          { name: 'Second Floor', source: 'Brochure p. 10', plan: plan(10, 'Second floor', 1000), rooms: [['Master’s Suite', '37 m²'], ['Bedroom', '19 m²'], ['Stairhall', '14 m²'], ['Closet', '11 m²'], ['Bath / WC', '9 m²'], ['Courtyard', '6 m²'], ['Balcony', '6 m²'], ['Bath / WC', '5 m²'], ['Safe', '1 m²']] },
        ],
      },
    ],
    finishes: finishes({
      ...KATAMPE_SERVICES,
      'Kitchen layout': { standard: '12 m² kitchen with separate store', source: 'Drawing p. 8' },
      'Wardrobes & closets': { standard: '11 m² closet and a safe in the master’s suite', source: 'Drawing p. 10' },
      'Bathroom provision': { standard: 'Every bedroom en-suite, with a visitor’s toilet', source: B },
      'Roads & parking': { standard: 'Forecourt parking at each home', source: 'Drawing p. 8' },
      Landscaping: { standard: 'Green area for relaxation', source: B },
      Amenities: { standard: 'Gym', source: B },
    }),
    // The plan Eden I was sold on. The page shows the delivery record instead, because it is complete.
    payment: payment({
      title: '12-month payment plan',
      stages: [{ label: 'Upon subscription', month: 0, percent: 50 }, { label: 'After 6 months', month: 6, percent: 20 }, { label: 'After 9 months', month: 9, percent: 20 }, { label: 'After 12 months', month: 12, percent: 10 }],
    }),
    gallery: [
      shot(12, 'The estate'), shot(11, 'The terraces'), shot(13, 'Front elevation'), shot(14, 'Living room'),
      shot(15, 'Kitchen'), shot(16, 'Dining area'), shot(17, 'Bedroom'),
    ],
  },
];
