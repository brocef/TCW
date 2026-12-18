import type {
    Axis,
    CapabilityDetail,
    CapabilityItem,
    TaxonomyDetail,
    TaxonomyItem,
    WorkItem,
} from "../model/types"

export type TClientData = {
    work: WorkItem[]
    taxonomy: TaxonomyItem[]
    capabilities: CapabilityItem[]
}

/** A taxonomy entry's or capability's detail. A work item's page is drawn by
 * `work-views.tsx` from its own answer. */
export type TDetail = TaxonomyDetail | CapabilityDetail

export type TDraft = Record<string, unknown> & { body?: string }

/** The taxonomy and capability editor. */
export type TEditorSession =
    | {
          mode: "create"
          /** Which opening of the editor this is (TCW-245 D7): a save's
           * answer changes the page only while its editor is still open. */
          id: number
          axis: Exclude<Axis, "work">
          draft: TDraft
      }
    | {
          mode: "core"
          id: number
          axis: Exclude<Axis, "work">
          ref: string
          revision: string
          draft: TDraft
          original: TDraft
          /** The body shown on the page holds more than the text edited
           * here (TCW-112 Design 4.5). */
          bodyNote?: boolean
      }
