/** One lookup for the web library and the offline MCP index. */
export const categories = [
  "stadium",
  "launcher",
  "grip",
  "case",
  "pass",
  "sticker",
];
const fold = (value) =>
  value
    .normalize("NFKC")
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]/gu, "");
const localNames = {
  stadium: [
    "arena",
    "battle stadium",
    "stadiums",
    "對戰盤",
    "对战盘",
    "戰鬥盤",
    "战斗盘",
    "競技場",
    "竞技场",
    "スタジアム",
  ],
  launcher: ["launchers", "發射器", "发射器", "ランチャー"],
  grip: ["grips", "握把", "手柄"],
  sticker: ["stickers", "貼紙", "贴纸"],
  case: ["cases", "收納盒", "收纳盒"],
  pass: ["beybattlepass", "戰鬥通行證", "战斗通行证", "戰鬥護照", "战斗护照"],
};

export function findEquipment(items, query = "", category) {
  const list = items.filter((r) => !category || r.category === category);
  if (!query.trim()) return list;
  const key = fold(query);
  if (!key) return [];
  const exact = list.filter((r) => fold(r.slug) === key);
  if (exact.length) return exact;
  const byCode = list.filter((r) =>
    [r.code, ...(r.aliases ?? [])].some((s) => fold(s) === key),
  );
  if (byCode.length) return byCode;
  const terms = query.split(/\s+/).map(fold).filter(Boolean);
  return list.filter((r) => {
    const fields = [
      r.code,
      r.slug,
      r.name,
      r.family,
      r.category,
      r.spin,
      ...(r.aliases ?? []),
      ...(r.colors ?? []),
      ...(r.keywords ?? []),
      ...localNames[r.category],
    ]
      .filter(Boolean)
      .map(fold);
    return (
      fields.some((s) => s.includes(key)) ||
      terms.every((t) => fields.some((s) => s.includes(t)))
    );
  });
}
