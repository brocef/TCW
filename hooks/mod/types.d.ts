export type ListedItem = {
    id: string
    key: string | null
    title: string
    stage: string
}

export type ItemList = {
    items: ListedItem[]
    readAt: number | null
    problem: string | null
}

declare module "claude-code" {
    interface PluginState {
        tcw: {
            items: Shaped<ItemList>
        }
    }
}
