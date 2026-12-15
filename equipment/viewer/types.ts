export type FileRecord = { path: string; sha256: string; bytes: number };
export type Item = {
  slug: string;
  name: string;
  code: string;
  category: string;
  family: string;
  layout?: string;
  spin?: string;
  status?: string;
  sizeMm: number[];
  triangles: number;
  colors: string[];
  files: Record<string, FileRecord>;
  keywords?: string[];
  aliases?: string[];
  references: string[];
};
export type Catalog = {
  assets: Item[];
  counts: Record<string, number>;
  revisions: { github: string; huggingFace: string };
  credit: { url: string; source: string };
};
export type Top = {
  id: string;
  label: string;
  url: string;
  shape: Record<string, number | string>;
};
export type Options = {
  item: Item;
  tops: Top[];
  tilt: number;
  speed: number;
  rate: number;
  aim: string;
  cover: boolean;
  trail: boolean;
};
export type Phase = "ready" | "spinning" | "paused" | "ended";
export type Sample = {
  time: number;
  rpm: number;
  rpm2?: number;
  contacts: number;
  hits: number;
  state: string;
};
export type Observer = {
  info: (sample: Sample) => void;
  phase: (state: Phase) => void;
  fail: () => void;
};
