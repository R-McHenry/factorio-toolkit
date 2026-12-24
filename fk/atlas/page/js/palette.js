// Colours: what a kind of machine, an item, a load and a state look like. One place for all of them.
import { rgb, mix, hsl, toHsl, hash } from './util.js';

export const GROUND = rgb('#14171a');

/** Trades: what an entity is for. The order is the order of the legend. */
export const TRADES = [
  { id: 'belt', label: 'Belts', color: '#78838c' },
  { id: 'hand', label: 'Inserters', color: '#cdb374' },
  { id: 'smelt', label: 'Furnaces', color: '#e8854a' },
  { id: 'make', label: 'Assemblers', color: '#5a9ee0' },
  { id: 'chem', label: 'Oil and chemistry', color: '#35b294' },
  { id: 'mine', label: 'Drills and pumpjacks', color: '#b98a5e' },
  { id: 'sci', label: 'Labs', color: '#c58bea' },
  { id: 'space', label: 'Rocketry', color: '#e6e8ea' },
  { id: 'power', label: 'Power plant', color: '#e9cf4f' },
  { id: 'pole', label: 'Poles', color: '#8b8f5a' },
  { id: 'pipe', label: 'Pipes and tanks', color: '#4a93a8' },
  { id: 'heat', label: 'Heat pipes', color: '#c2603f' },
  { id: 'store', label: 'Chests', color: '#a99a86' },
  { id: 'robot', label: 'Roboports', color: '#8fd3d8' },
  { id: 'beacon', label: 'Beacons', color: '#8c7de0' },
  { id: 'guard', label: 'Defence', color: '#d8545c' },
  { id: 'signal', label: 'Circuits', color: '#69b764' },
  { id: 'other', label: 'Other', color: '#94989c' },
];
TRADES.forEach(t => { t.rgb = rgb(t.color); });
export const TRADE = Object.fromEntries(TRADES.map((t, i) => [t.id, i]));

const KIND = {
  'transport-belt': 'belt', 'underground-belt': 'belt', splitter: 'belt', loader: 'belt', 'loader-1x1': 'belt', 'linked-belt': 'belt',
  inserter: 'hand', furnace: 'smelt', 'assembling-machine': 'make', lab: 'sci', 'mining-drill': 'mine',
  'rocket-silo': 'space', 'cargo-landing-pad': 'space', 'cargo-bay': 'space', 'space-platform-hub': 'space', 'asteroid-collector': 'space', thruster: 'space',
  generator: 'power', boiler: 'power', reactor: 'power', 'solar-panel': 'power', accumulator: 'power', 'burner-generator': 'power',
  'electric-energy-interface': 'power', 'fusion-reactor': 'power', 'fusion-generator': 'power', 'lightning-attractor': 'power',
  'electric-pole': 'pole', 'power-switch': 'pole',
  pipe: 'pipe', 'pipe-to-ground': 'pipe', 'storage-tank': 'pipe', pump: 'pipe', 'offshore-pump': 'pipe', 'infinity-pipe': 'pipe', valve: 'pipe',
  'heat-pipe': 'heat', container: 'store', 'logistic-container': 'store', 'infinity-container': 'store', 'linked-container': 'store', 'temporary-container': 'store',
  roboport: 'robot', beacon: 'beacon',
  'ammo-turret': 'guard', 'electric-turret': 'guard', 'fluid-turret': 'guard', 'artillery-turret': 'guard', turret: 'guard', 'land-mine': 'guard', wall: 'guard', gate: 'guard', radar: 'guard',
  'constant-combinator': 'signal', 'arithmetic-combinator': 'signal', 'decider-combinator': 'signal', 'selector-combinator': 'signal', lamp: 'signal', 'programmable-speaker': 'signal', 'display-panel': 'signal',
};
export function tradeOf(name, kind) {
  if (/^(chemical-plant|oil-refinery|centrifuge|cryogenic-plant|electromagnetic-plant|biochamber)$/.test(name)) return TRADE.chem;
  return TRADE[KIND[kind] || 'other'];
}
/** The game's own chest colours. */
export const CHEST = {
  'passive-provider-chest': rgb('#cf4b41'), 'requester-chest': rgb('#4a8fd6'), 'storage-chest': rgb('#dfb63f'),
  'active-provider-chest': rgb('#9c5fc4'), 'buffer-chest': rgb('#58ad52'), 'infinity-chest': rgb('#d58ad8'),
};
export const TIER = {
  'transport-belt': rgb('#d9b23c'), 'fast-transport-belt': rgb('#d8504a'), 'express-transport-belt': rgb('#4b9fe0'), 'turbo-transport-belt': rgb('#7fc24d'),
};
export const tierOf = name => TIER[/^turbo/.test(name) ? 'turbo-transport-belt' : /^express/.test(name) ? 'express-transport-belt' : /^fast/.test(name) ? 'fast-transport-belt' : 'transport-belt'];

// ---- items ---------------------------------------------------------------
const ITEMS = {
  'iron-ore': '#7ba0bd', 'iron-plate': '#c3d3de', 'steel-plate': '#9b93e0', 'copper-ore': '#c96a3c', 'copper-plate': '#f0935a', 'copper-cable': '#e2714a',
  coal: '#5d6066', stone: '#b7a37a', 'stone-brick': '#c98f6b', concrete: '#a8a59f', 'refined-concrete': '#8f9aa0', wood: '#9c6f3f',
  'iron-gear-wheel': '#93a7a2', 'iron-stick': '#a9b7bd', pipe: '#8f8a80', 'electronic-circuit': '#5cc05c', 'advanced-circuit': '#e0524f', 'processing-unit': '#4d7fe6',
  'plastic-bar': '#e9ecef', sulfur: '#e6d84a', battery: '#c9b257', explosives: '#d8743d', 'engine-unit': '#b2795a', 'electric-engine-unit': '#c65a4f', 'low-density-structure': '#d8b987',
  'flying-robot-frame': '#a7bcc9', 'rocket-fuel': '#e2a23c', 'solid-fuel': '#7d6a55', 'uranium-ore': '#74b83c', 'uranium-235': '#a6ea4a', 'uranium-238': '#5f9a3a', 'uranium-fuel-cell': '#9ad24e',
  'automation-science-pack': '#e2554e', 'logistic-science-pack': '#63c558', 'military-science-pack': '#8f98a5', 'chemical-science-pack': '#4fc3dc', 'production-science-pack': '#b468dc', 'utility-science-pack': '#e8cd4a', 'space-science-pack': '#eef1f3',
  water: '#3f86c6', steam: '#c9d3d8', 'crude-oil': '#5b5563', 'heavy-oil': '#c8703a', 'light-oil': '#e0b14a', 'petroleum-gas': '#9a86b8', 'sulfuric-acid': '#c9d43a', lubricant: '#5fae4c',
  'transport-belt': '#d9b23c', inserter: '#d8a83a', 'productivity-module': '#d1733f', 'speed-module': '#4aa0d8', 'speed-module-2': '#4aa0d8',
};
const itemCache = new Map(Object.entries(ITEMS).map(([k, v]) => [k, rgb(v)]));
const guessed = new Set();
/** An item's everyday colour; one not listed takes the main colour of its icon once that is in. */
export function itemColor(name) {
  let c = itemCache.get(name);
  if (!c) { c = hsl(hash(name) % 360, 0.38, 0.62); itemCache.set(name, c); guessed.add(name); }
  return c;
}
export function learnItemColor(name, avg) {
  if (!guessed.has(name)) return false;
  const [H, S, L] = toHsl(avg);
  itemCache.set(name, hsl(H, Math.min(0.75, S * 1.35), Math.max(0.52, Math.min(0.78, L * 1.25))));
  guessed.delete(name);
  return true;
}

// ---- load, 0 to 1 --------------------------------------------------------
const LOAD = [[0, '#2f7d4f'], [0.35, '#4fae4a'], [0.65, '#cfc03e'], [0.85, '#ee8f33'], [1, '#ea3f3f']].map(([t, c]) => [t, rgb(c)]);
export function loadColor(v) {
  if (v <= 0) return LOAD[0][1];
  for (let i = 1; i < LOAD.length; i++) if (v <= LOAD[i][0]) return mix(LOAD[i - 1][1], LOAD[i][1], (v - LOAD[i - 1][0]) / (LOAD[i][0] - LOAD[i - 1][0]));
  return LOAD[LOAD.length - 1][1];
}
export const EMPTY = rgb('#4b5359');
export const NONE = rgb('#3d444a');

export const GOOD = rgb('#3fb668'), WARN = rgb('#f0b03a'), BAD = rgb('#ea4a4a'), COOL = rgb('#5aa9f0');

// ---- the game's status words, gathered by what they mean -------------------
export const STATUS = {
  working: ['Working', '#46b96b'], normal: ['Standing, in order', '#6f9a80'], fully_charged: ['Fully charged', '#6f9a80'], charging: ['Charging', '#6f9a80'], discharging: ['Discharging', '#6f9a80'],
  full_output: ['Output full', '#5aa9f0'], waiting_for_space_in_destination: ['Waits for space to drop', '#4b83c4'],
  waiting_for_source_items: ['Hand waits for items', '#b79a4c'], item_ingredient_shortage: ['Short of ingredients', '#f0a236'], no_ingredients: ['No ingredients', '#e07a2f'],
  fluid_ingredient_shortage: ['Short of a fluid', '#d9b23c'], missing_science_packs: ['Missing science packs', '#c58bea'], no_research_in_progress: ['No research', '#8d7ba8'],
  no_fuel: ['No fuel', '#ea4a4a'], no_power: ['No power', '#ff3b6b'], low_power: ['Low power', '#f06a5a'], no_ammo: ['No ammunition', '#ff5a3b'],
  no_minable_resources: ['Ore run out', '#a06a4a'], no_recipe: ['No recipe', '#a8a8b8'], disabled_by_control_behavior: ['Switched off by a signal', '#7f8a99'], disabled: ['Switched off', '#7f8a99'],
  waiting_for_target_to_be_built: ['Waits for a ghost', '#8fa9c9'], waiting_to_launch_rocket: ['Rocket ready', '#e6e8ea'], preparing_rocket_for_launch: ['Rocket ready', '#e6e8ea'],
  frozen: ['Frozen', '#9fd0ea'], marked_for_deconstruction: ['Marked to go', '#ea4a4a'], ghost: ['Ghost, not built yet', '#7aa7d8'], '': ['Standing', '#59636b'],
};
export const statusOf = w => STATUS[w] || [pretty0(w), '#c08fd0'];
const pretty0 = w => { w = String(w).replace(/[_-]/g, ' '); return w[0].toUpperCase() + w.slice(1); };

/** Age: old pieces cool and dark, new ones warm and light. One lightness ramp, so it reads without hue. */
const AGE = ['#31465e', '#3d6f8c', '#4f9c98', '#93bf7c', '#e8d26a', '#fff3c4'].map(rgb);
export function ageColor(f) {
  const x = Math.max(0, Math.min(0.9999, f)) * (AGE.length - 1), i = x | 0;
  return mix(AGE[i], AGE[i + 1], x - i);
}
