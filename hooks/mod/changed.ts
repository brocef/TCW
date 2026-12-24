/** What is told that a list of records changed, once a part of the mod has asked for that. */
let tell: () => void = () => {}

export function whenAListChanges(told: () => void): void {
    tell = told
}

/** Says that a list may have other entries now, or the same ones in another order. */
export function aListChanged(): void {
    tell()
}
