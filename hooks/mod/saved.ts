import { atom, read, update } from "claude-code"
import type { EngineInterface } from "claude-code"

import { joinAnswers } from "./answers"
import {
    changeAnswers,
    changeQuestions,
    highestCounts,
    keepCounts,
    keepTyped,
    keptQuestions,
    numberTyped,
    replaceQuestions,
} from "./kept"
import type { Joined } from "./questions"
import {
    isUnsent,
    joinQuestions,
    liveQuestions,
    sizeOf,
    waitingOrUnsent,
} from "./questions"
import { openSessions } from "./sessions"
import type { Conversation, QuestionList, SavedQuestions } from "./types"

/**
 * Each conversation's question list has a file of its own in the person's Claude Code
 * folder, written as soon as the list changes. Claude Code writes its copy at the end of
 * a turn, and an older one does not bring that copy back. The file also lets the person
 * bring the questions of the last session into a new one.
 */

const SHAPE = 1
const DAY = 86_400_000
const KEPT_FOR = 30 * DAY
/**
 * What Claude Code allows. It is more than a new question may take a list to, since
 * closing questions is never refused and can add a little.
 */
const LARGEST_READ = 100_000

const NOT_MET: Conversation = {
    id: null,
    writer: "",
    isForeign: false,
    left: null,
    isLeftShown: false,
}

/**
 * Claude Code empties this when it swaps another conversation in, and keeps it when it
 * loads the mod again. So it says whether the conversation's file was looked for.
 */
const conversation = atom(
    { plugin: "tcw", key: "conversation" } as const,
    NOT_MET,
    { shape: "conversation-1" }
)

let last: Promise<unknown> = Promise.resolve()

/**
 * Does the work on files one after another, so that an older list never comes last.
 * Nobody is told when some of it fails: the list on screen is right all the same, and a
 * mod can only log to the chat.
 */
function inTurn<T>(work: () => Promise<T>): Promise<T | undefined> {
    const done = last.then(work).catch(() => undefined)
    last = done
    return done
}

/** The folder of the files, or null where the person's own folder is not known. */
async function folderOf($: EngineInterface): Promise<string | null> {
    const named = await $.env.get("CLAUDE_CONFIG_DIR")
    const home = (await isOnWindows($))
        ? await $.env.get("USERPROFILE")
        : await $.env.get("HOME")
    const own = named || (home && `${home}/.claude`)
    return own ? `${own}/tcw-questions` : null
}

/** Every Windows has this variable. Claude Code 2.1.299 cannot say which system it is on. */
async function isOnWindows($: EngineInterface): Promise<boolean> {
    return (await $.env.get("OS")) === "Windows_NT"
}

type Found = { saved: SavedQuestions | null; isForeign: boolean }

/** A session's file. One that is missing, cut short or of another form counts as none. */
async function readFile($: EngineInterface, id: string): Promise<Found> {
    try {
        const text = await $.fs.read(`${await folderOf($)}/${id}.json`)
        const value: unknown = JSON.parse(text)
        if (isRecord(value) && Number.isInteger(value.shape)) {
            if (value.shape !== SHAPE) return { saved: null, isForeign: true }
            if (isSaved(value) && value.session === id)
                return { saved: value, isForeign: false }
        }
    } catch {
        // As above.
    }
    return { saved: null, isForeign: false }
}

async function writeFile(
    $: EngineInterface,
    saved: SavedQuestions
): Promise<void> {
    const folder = await folderOf($)
    if (folder === null) return
    if (!(await $.fs.exists(folder)) && !(await isOnWindows($))) {
        try {
            // Before 2.1.325 Claude Code makes folders and files that others can read.
            await $.process.run(["mkdir", "-m", "700", folder])
        } catch {
            // Claude Code then makes the folder.
        }
    }
    await $.fs.write(
        `${folder}/${saved.session}.json`,
        JSON.stringify(saved, null, 2)
    )
}

/**
 * Writes this conversation's list as it is now, once it has the answers of another terminal
 * that wrote the file last. `held` is what the file held, for a list
 * that did not change here: its questions may have been brought into another session.
 */
async function writeList(
    $: EngineInterface,
    held: SavedQuestions | null,
    isEnded = false
): Promise<void> {
    const { id, writer, isForeign } = await read($, conversation)
    if (id === null || isForeign) return
    const { saved } = await readFile($, id)
    if (saved !== null && saved.writer !== writer)
        await takeAnswers($, saved.list)
    await writeFile($, {
        shape: SHAPE,
        session: id,
        root: await $.session.root(),
        savedAt: await $.clock.now(),
        isEnded,
        writer,
        ...(held?.takenBy === undefined ? {} : { takenBy: held.takenBy }),
        list: await keptQuestions($),
    })
}

/** Puts the later answers of another terminal in this one's list. */
async function takeAnswers(
    $: EngineInterface,
    from: QuestionList
): Promise<void> {
    const typed = await numberTyped($)
    await changeAnswers($, (own) => joinAnswers(own, from, typed))
}

/** Whether the conversation on screen is one whose file was not looked for yet. */
export async function isUnmet($: EngineInterface): Promise<boolean> {
    try {
        return (await read($, conversation)).id !== (await $.session.id())
    } catch {
        return false
    }
}

/**
 * Once for each conversation that comes on screen: takes the list from its file, and
 * looks for what the last session left.
 */
export async function meetConversation($: EngineInterface): Promise<void> {
    if (!(await isUnmet($))) return
    await inTurn(() => meet($))
    const id = await $.session.id()
    // Two events may notice one new conversation at the same time.
    if (look?.id === id) return
    const mine = { id, isWanted: true }
    look = mine
    // Not waited for: it may read many files, and run a program.
    void lookForLeft($, mine)
        .catch(() => undefined)
        .finally(() => {
            if (look === mine) look = null
        })
}

/** Looking for what the last session left, in the conversation with this ID. */
type Look = { id: string; isWanted: boolean }

/** The one that is not done yet. The person's next message makes it unwanted. */
let look: Look | null = null

async function meet($: EngineInterface): Promise<void> {
    if (!(await isUnmet($))) return
    const id = await $.session.id()
    const { saved, isForeign } = await readFile($, id)
    const own = await keptQuestions($)
    // The file is older only when a later change could not be written. An answer changes no
    // time of the list, so either one may have answers that the other does not.
    if (saved !== null && changedAt(saved.list) >= changedAt(own))
        await replaceQuestions($, joinAnswers(saved.list, own))
    const writer = crypto.randomUUID()
    await update($, conversation, () => ({ ...NOT_MET, id, writer, isForeign }))
    // A session that was killed left a file with the mark of the running copy that died
    // in it. With this one's mark, `endConversation` can note its end. One without a
    // file, but with a list, is a copy of another session.
    if (saved !== null || own.questions.length > 0) await writeList($, saved)
}

async function lookForLeft($: EngineInterface, mine: Look): Promise<void> {
    const { id } = mine
    // One that has a file had questions of its own.
    const hasOwn = async () => (await readFile($, id)).saved !== null
    if (await inTurn(hasOwn)) return
    const earlier = await earlierSessions($, id)
    await inTurn(async () => {
        const last = lastOver(earlier)
        if (last === null || !(await canBeBrought($, id, last))) return
        // The conversation may have got a message or a question meanwhile.
        if (!mine.isWanted || (await hasOwn())) return
        const count = liveQuestions(last.list).length
        const answers = last.list.questions.filter(isUnsent).length
        await update($, conversation, (now) =>
            now.id === id
                ? {
                      ...now,
                      left: { session: last.session, count, answers },
                      isLeftShown: true,
                  }
                : now
        )
    })
}

/** What the last session left, when the person is to be told of it. */
export async function shownAsLeft(
    $: EngineInterface
): Promise<Conversation["left"]> {
    const { left, isLeftShown } = await read($, conversation)
    return isLeftShown ? left : null
}

/** Writes the list, just changed, to the conversation's file. */
export async function saveQuestions($: EngineInterface): Promise<void> {
    await inTurn(() => writeList($, null))
}

/**
 * Brings the answers in the file up to date. The file may hold a later list than this
 * terminal does, from another terminal or from before the person went back, and that list
 * stays: only the later answers are put in it.
 */
export async function saveAnswers($: EngineInterface): Promise<void> {
    await inTurn(async () => {
        const { id, writer } = await read($, conversation)
        if (id === null) return
        // A file in the form of a newer TCW counts as none, and `writeList` leaves it alone.
        const { saved } = await readFile($, id)
        const own = await keptQuestions($)
        if (saved === null && own.questions.length === 0) return
        if (saved === null || changedAt(saved.list) < changedAt(own)) {
            await writeList($, saved)
            return
        }
        const list = joinAnswers(saved.list, own)
        if (saved.writer !== writer) await takeAnswers($, saved.list)
        if (list === saved.list) return
        await writeFile($, {
            ...saved,
            // To type an answer is to use the session.
            savedAt: await $.clock.now(),
            isEnded: false,
            writer,
            list,
        })
    })
}

/**
 * Before a message of the person's: they no longer need to be told what the last session
 * left, and the file is brought up to date. After going back in the conversation, that is
 * the moment the rest of it is gone for good. The file is written also when it holds the
 * list already: its date says when the session was last used, should it be killed.
 */
export async function beforeMessage($: EngineInterface): Promise<void> {
    await meetConversation($)
    if (look !== null) look.isWanted = false
    await inTurn(async () => {
        const { id, isLeftShown } = await read($, conversation)
        if (isLeftShown)
            await update($, conversation, (now) => ({
                ...now,
                isLeftShown: false,
            }))
        if (id === null) return
        const { saved } = await readFile($, id)
        const list = await keptQuestions($)
        if (saved === null && list.questions.length === 0) return
        await writeList($, saved)
    })
}

/** Notes in the file that its session has ended, so that another one may offer it. */
export async function endConversation($: EngineInterface): Promise<void> {
    await keepTyped($)
    await inTurn(async () => {
        const { id, writer } = await read($, conversation)
        if (id === null) return
        const { saved } = await readFile($, id)
        const own = await keptQuestions($)
        if (saved === null) {
            if (own.questions.length === 0) return
            await writeList($, null, true)
        } else {
            const list = joinAnswers(saved.list, own)
            const isOwn = saved.writer === writer
            // Another terminal has the conversation open, and opened it later or went on in
            // it. This one has no answer for it.
            if (!isOwn && list === saved.list) return
            if (isOwn && changedAt(own) > changedAt(saved.list))
                await writeList($, saved, true)
            // An older list is that of a person who went back and sent nothing. The
            // conversation is then resumed whole, so the whole list stays.
            else
                await writeFile($, {
                    ...saved,
                    savedAt: await $.clock.now(),
                    isEnded: true,
                    writer,
                    list,
                })
        }
        await dateLast($, id)
    })
}

/**
 * Gives a session that has just ended a later date than all others of its folder. It has
 * one already, unless the clock was set back since one of them was written: its questions
 * would then never be offered. Done after the end is noted, since Claude Code allows
 * little time for an exit.
 */
async function dateLast($: EngineInterface, id: string): Promise<void> {
    const { saved } = await readFile($, id)
    const [other] = await filesHere($, id)
    if (saved !== null && other !== undefined && other.savedAt >= saved.savedAt)
        await writeFile($, { ...saved, savedAt: other.savedAt + 1 })
}

/**
 * The files of the other sessions in this folder, the latest first. They go by the date in
 * the file: that of the file itself is later when its questions were brought back since.
 */
async function filesHere(
    $: EngineInterface,
    id: string
): Promise<SavedQuestions[]> {
    const root = await $.session.root()
    const all: SavedQuestions[] = []
    for (const file of await savedFiles($)) {
        if (file.id === id) continue
        const { saved } = await readFile($, file.id)
        if (saved?.root === root) all.push(saved)
    }
    return all.sort((one, other) => other.savedAt - one.savedAt)
}

/** The files of earlier sessions, and which sessions are open now, if that is known. */
type Earlier = { files: SavedQuestions[]; open: Set<string> | null }

/**
 * Reads the files first and asks which sessions are open after that: one opened in between
 * would else look closed. Asks only where an answer can matter. The other work on files
 * does not wait for the answer, since a message and an agent's question wait for that work.
 */
async function earlierSessions(
    $: EngineInterface,
    id: string
): Promise<Earlier> {
    const files = (await inTurn(() => filesHere($, id))) ?? []
    for (const file of files)
        if (await canBeBrought($, id, file))
            return { files, open: await openSessions($, id) }
    return { files, open: null }
}

/**
 * The last session in this folder that is over. When all of its questions were settled, no
 * older one is looked for.
 */
function lastOver({ files, open }: Earlier): SavedQuestions | null {
    return files.find((file) => isOver(file, open)) ?? null
}

/**
 * Whether a session is over, so that its questions may be offered in another. The file says
 * so when the session ended. One that was killed could not note that, and one that ended in
 * one terminal may be open in another: Claude Code's own list tells, where there is one.
 */
function isOver(
    { session, isEnded }: SavedQuestions,
    open: Set<string> | null
): boolean {
    return open === null ? isEnded : !open.has(session)
}

/** Whether a file has questions that can be brought here, and that no other session took. */
async function canBeBrought(
    $: EngineInterface,
    id: string,
    { session, takenBy, list }: SavedQuestions
): Promise<boolean> {
    const { brought = [] } = await keptQuestions($)
    // The person may have gone back to before they brought them here.
    const isTaken =
        takenBy !== undefined && (takenBy !== id || brought.includes(session))
    return !isTaken && waitingOrUnsent(list).length > 0
}

const NOTHING_LEFT =
    "No earlier session in this folder left questions to bring back."

/** Brings the last session's questions into this list, and says in words what it did. */
export async function bringBack($: EngineInterface): Promise<string> {
    await meetConversation($)
    const { id } = await read($, conversation)
    if (id === null) return NOTHING_LEFT
    // Asked again, since a session offered before may have been resumed.
    const earlier = await earlierSessions($, id)
    return (await inTurn(() => bring($, id, earlier))) ?? NOTHING_LEFT
}

/** The one the person was told of, unless it cannot be brought any more, or else the last. */
async function chosen(
    $: EngineInterface,
    id: string,
    earlier: Earlier
): Promise<SavedQuestions | null> {
    const { left } = await read($, conversation)
    const told = earlier.files.find(({ session }) => session === left?.session)
    for (const one of [told, lastOver(earlier)]) {
        if (!one || !isOver(one, earlier.open)) continue
        // It may have been opened or brought back elsewhere since its file was read.
        const { saved } = await readFile($, one.session)
        const isSame = saved?.writer === one.writer
        if (saved && isSame && (await canBeBrought($, id, saved))) return saved
    }
    return null
}

async function bring(
    $: EngineInterface,
    id: string,
    earlier: Earlier
): Promise<string> {
    // The person may have gone to another conversation while the command ran. A value read
    // here is still the one from before that, but the session's ID is not.
    const isHere = (await $.session.id()) === id
    const saved = isHere ? await chosen($, id, earlier) : null
    if (saved === null) return NOTHING_LEFT

    const floor = await highestCounts($, id)
    const none: Omit<Joined, "list"> = {
        numbers: [],
        closed: [],
        problem: null,
    }
    let joined = none
    const { counts } = await changeQuestions($, (now) => {
        joined = none
        // The command may have been given twice at once.
        if (now.brought?.includes(saved.session)) return now
        const { list, ...rest } = joinQuestions(
            now,
            saved.list,
            saved.session,
            floor
        )
        joined = rest
        return list
    })
    if (joined.problem !== null) return joined.problem
    const { numbers, closed } = joined
    if (numbers.length + closed.length === 0) return NOTHING_LEFT
    await keepCounts($, id, counts)
    await update($, conversation, (now) => ({
        ...now,
        left: null,
        isLeftShown: false,
    }))
    try {
        await writeList($, null)
        await writeFile($, { ...saved, takenBy: id })
    } catch {
        // They are in the list, which is what the person asked for.
    }
    const waiting = `Back in the list: ${numbers.join(", ")}. Claude gets them with your next message.`
    const answers = (are: string) =>
        `Your answers to closed questions ${are}: ${closed.join(", ")}.`
    if (closed.length === 0) return waiting
    if (numbers.length === 0) return answers("are back")
    return `${waiting} ${answers("are back too")}`
}

type SavedFile = { id: string; path: string; size: number; mtimeMs: number }

async function savedFiles($: EngineInterface): Promise<SavedFile[]> {
    const folder = await folderOf($)
    if (folder === null) return []
    return (await $.fs.list(folder))
        .filter(({ name, kind }) => kind === "file" && name.endsWith(".json"))
        .map(({ name, size, mtimeMs }) => ({
            id: name.replace(/\.json$/, ""),
            path: `${folder}/${name}`,
            size,
            mtimeMs,
        }))
}

/** How the text of a session's file starts, also in a form of a newer TCW. */
const START = /^\{\s*"shape":\s*\d+,\s*"session":\s*"([^"]+)"/
const SESSION_ID = /^[\da-f]{8}(-[\da-f]{4}){3}-[\da-f]{12}$/

/**
 * Whether TCW wrote a file, since the person may have made the folder a link to one of
 * their own. Its text must name the session its name does, which also holds for one that
 * was cut short. An empty one must have a session's ID for its name.
 */
async function isOurs(
    $: EngineInterface,
    { id, path, size }: SavedFile
): Promise<boolean> {
    if (size === 0) return SESSION_ID.test(id)
    return START.exec(await $.fs.read(path))?.[1] === id
}

/**
 * Deletes the files that nobody wrote for 30 days. Before Claude Code 2.1.333 a mod
 * cannot delete a file, so there it is emptied, and a later version deletes it.
 */
export async function removeOldFiles($: EngineInterface): Promise<void> {
    await inTurn(async () => {
        const id = await $.session.id()
        const before = (await $.clock.now()) - KEPT_FOR
        for (const file of await savedFiles($)) {
            if (file.id === id || file.mtimeMs >= before) continue
            try {
                if (await isOurs($, file)) await removeFile($, file)
            } catch {
                // One that cannot be read, deleted or emptied stays, and the rest go.
            }
        }
    })
}

async function removeFile(
    $: EngineInterface,
    { path, size }: SavedFile
): Promise<void> {
    try {
        await $.fs.remove(path)
    } catch {
        if (size > 0) await $.fs.write(path, "")
    }
}

function changedAt({ changed }: QuestionList): number {
    return changed ?? 0
}

/** The file can be changed by anyone who can write in the folder, so its form is checked. */
function isSaved(value: Record<string, unknown>): value is SavedQuestions {
    return (
        typeof value.session === "string" &&
        typeof value.root === "string" &&
        typeof value.savedAt === "number" &&
        typeof value.isEnded === "boolean" &&
        typeof value.writer === "string" &&
        isTextOrNone(value.takenBy) &&
        isList(value.list)
    )
}

function isList(value: unknown): value is QuestionList {
    return (
        isRecord(value) &&
        isRecord(value.counts) &&
        Object.values(value.counts).every(Number.isInteger) &&
        isRecord(value.titles) &&
        Object.values(value.titles).every(
            (title) => typeof title === "string"
        ) &&
        Array.isArray(value.questions) &&
        value.questions.every(isQuestion) &&
        isNumberOrNone(value.changed) &&
        isTextsOrNone(value.brought) &&
        isTextsOrNone(value.untold) &&
        sizeOf(value as QuestionList) <= LARGEST_READ
    )
}

function isQuestion(value: unknown): boolean {
    return (
        isRecord(value) &&
        /^\d+(\.\d+)+$/.test(String(value.number)) &&
        typeof value.number === "string" &&
        ["open", "assumed", "answered", "withdrawn"].includes(
            String(value.state)
        ) &&
        [
            value.text,
            value.background,
            value.item,
            value.assumption,
            value.askedBy,
        ].every(isTextOrNone) &&
        isNumberOrNone(value.closed) &&
        (value.answer === undefined || isAnswer(value.answer))
    )
}

function isAnswer(value: unknown): boolean {
    return (
        isRecord(value) &&
        typeof value.at === "number" &&
        isTextOrNone(value.text) &&
        isTextOrNone(value.missed) &&
        isNumberOrNone(value.sentAt)
    )
}

function isRecord(value: unknown): value is Record<string, unknown> {
    return typeof value === "object" && value !== null && !Array.isArray(value)
}

function isTextOrNone(value: unknown): boolean {
    return value === undefined || typeof value === "string"
}

function isTextsOrNone(value: unknown): boolean {
    return (
        value === undefined ||
        (Array.isArray(value) && value.every((one) => typeof one === "string"))
    )
}

function isNumberOrNone(value: unknown): boolean {
    return value === undefined || typeof value === "number"
}
