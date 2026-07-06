// Цвет-акцент по названию команды. Результаты и зачёт приходят из Jolpica,
// где нет цветов команд, поэтому подбираем их здесь по имени (по подстроке).
// Порядок важен: "red bull" проверяем раньше "racing bulls"/"rb".
const TABLE: Array<[string, string]> = [
  ["red bull", "#3671C6"],
  ["racing bull", "#6692FF"],
  ["rb f1", "#6692FF"],
  ["alphatauri", "#6692FF"],
  ["ferrari", "#E8002D"],
  ["mercedes", "#27F4D2"],
  ["mclaren", "#FF8000"],
  ["aston", "#229971"],
  ["alpine", "#0093CC"],
  ["williams", "#64C4FF"],
  ["haas", "#B6BABD"],
  ["cadillac", "#E1E1E1"],
  ["audi", "#F50537"],
  ["sauber", "#F50537"],
  ["kick", "#F50537"],
]

export function teamColor(name?: string | null): string | undefined {
  if (!name) return undefined
  const n = name.toLowerCase()
  for (const [key, color] of TABLE) {
    if (n.includes(key)) return color
  }
  return undefined
}
