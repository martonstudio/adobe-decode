# Render queue and output modules

Function list: the writable attributes and the methods of the After Effects scripting objects RenderQueue, RenderQueueItem, OutputModule, RQItemCollection, OMCollection (After Effects Scripting Guide; the list is `areas/_checklist.json`). Route: `py_aep` 0.20.0, snake_case names.
Proof: `after-effects.md:N` and `aep-decode/AGENTS.md:N` are line numbers in those files. Several of those proofs were run on 0.17.0 (pin note at the end of after-effects.md).
Inherited members (Layer's name and enabled come from PropertyBase; an AVLayer is also a Layer) are listed once, under the object that defines them in the guide.

## Functions

| function | object | py_aep route | status | proof |
|---|---|---|---|---|
| RenderQueue.queueNotify | RenderQueue | none | not possible | runtime action of the running application (render, pause, stop, Media Encoder, notifications, window); nothing in the .aep. aerender renders instead (aep-decode/AGENTS.md:Step 5) |
| RenderQueue.item | RenderQueue | `render_queue.items` (read) | changes nothing | lookup; no file change |
| RenderQueue.pauseRendering | RenderQueue | none | not possible | runtime action of the running application (render, pause, stop, Media Encoder, notifications, window); nothing in the .aep. aerender renders instead (aep-decode/AGENTS.md:Step 5) |
| RenderQueue.render | RenderQueue | none | not possible | runtime action of the running application (render, pause, stop, Media Encoder, notifications, window); nothing in the .aep. aerender renders instead (aep-decode/AGENTS.md:Step 5) |
| RenderQueue.showWindow | RenderQueue | none | not possible | runtime action of the running application (render, pause, stop, Media Encoder, notifications, window); nothing in the .aep. aerender renders instead (aep-decode/AGENTS.md:Step 5) |
| RenderQueue.stopRendering | RenderQueue | none | not possible | runtime action of the running application (render, pause, stop, Media Encoder, notifications, window); nothing in the .aep. aerender renders instead (aep-decode/AGENTS.md:Step 5) |
| RenderQueue.queueInAME | RenderQueue | none | not possible | runtime action of the running application (render, pause, stop, Media Encoder, notifications, window); nothing in the .aep. aerender renders instead (aep-decode/AGENTS.md:Step 5) |
| RenderQueueItem.logType | RenderQueueItem | `RenderQueueItem.log_type` (set) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.queueItemNotify | RenderQueueItem | `RenderQueueItem.queue_item_notify` (set) | not possible | a per-item notification of the running application, not stored in the .aep |
| RenderQueueItem.render | RenderQueueItem | `RenderQueueItem.render` (set) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.skipFrames | RenderQueueItem | `RenderQueueItem.skip_frames` (set) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.timeSpanDuration | RenderQueueItem | `RenderQueueItem.time_span_duration` (set) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.timeSpanStart | RenderQueueItem | `RenderQueueItem.time_span_start` (set) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.applyTemplate | RenderQueueItem | `RenderQueueItem.apply_template` (method) | unverified | py_aep writes it; no run recorded; templates live in the machine's AE preferences, not the .aep (aep-decode/AGENTS.md:28,How a project is put together) |
| RenderQueueItem.duplicate | RenderQueueItem | `RenderQueueItem.duplicate` (method) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.getSetting | RenderQueueItem | `RenderQueueItem.get_setting` (method) | changes nothing | read; no file change |
| RenderQueueItem.getSettings | RenderQueueItem | `RenderQueueItem.get_settings` (method) | changes nothing | read; no file change |
| RenderQueueItem.outputModule | RenderQueueItem | `item.output_modules` (read) | changes nothing | lookup; no file change |
| RenderQueueItem.remove | RenderQueueItem | `RenderQueueItem.remove` (method) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.saveAsTemplate | RenderQueueItem | none | not possible | a template is saved into the machine's AE preferences, not the .aep |
| RenderQueueItem.setSetting | RenderQueueItem | `RenderQueueItem.settings` (set) | unverified | py_aep writes it; no run recorded |
| RenderQueueItem.setSettings | RenderQueueItem | `RenderQueueItem.settings` (set) | unverified | py_aep writes it; no run recorded |
| OutputModule.file | OutputModule | `OutputModule.file` (set) | unverified | py_aep writes it; no run recorded |
| OutputModule.includeSourceXMP | OutputModule | `OutputModule.include_source_xmp` (set) | unverified | py_aep writes it; no run recorded |
| OutputModule.postRenderAction | OutputModule | `OutputModule.post_render_action` (set) | unverified | py_aep writes it; no run recorded |
| OutputModule.applyTemplate | OutputModule | `OutputModule.apply_template` (method) | unverified | py_aep writes it; no run recorded; templates live in the machine's AE preferences, not the .aep (aep-decode/AGENTS.md:28,How a project is put together) |
| OutputModule.getSetting | OutputModule | `OutputModule.get_setting` (method) | changes nothing | read; no file change |
| OutputModule.getSettings | OutputModule | `OutputModule.get_settings` (method) | changes nothing | read; no file change |
| OutputModule.remove | OutputModule | `OutputModule.remove` (method) | unverified | py_aep writes it; no run recorded |
| OutputModule.saveAsTemplate | OutputModule | none | not possible | a template is saved into the machine's AE preferences, not the .aep |
| OutputModule.setSetting | OutputModule | `OutputModule.settings` (set) | unverified | py_aep writes it; no run recorded |
| OutputModule.setSettings | OutputModule | `OutputModule.settings` (set) | unverified | py_aep writes it; no run recorded |
| RQItemCollection.add | RQItemCollection | `RenderQueue.add` | unverified | aep-decode/AGENTS.md:301,adding render queue items is in the untested list; after-effects.md:124,py_aep-made items have no output path |
| OMCollection.add | OMCollection | `RenderQueueItem.add` | unverified | py_aep writes it; no run recorded |

## Not done

none
