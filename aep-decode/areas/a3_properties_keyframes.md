# Properties, keyframes, expressions, effects by match name

Function list: the writable attributes and the methods of the After Effects scripting objects PropertyBase, PropertyGroup, Property (After Effects Scripting Guide; the list is `areas/_checklist.json`). Route: `py_aep` 0.20.0, snake_case names.
Proof: `after-effects.md:N` and `aep-decode/AGENTS.md:N` are line numbers in those files. Several of those proofs were run on 0.17.0 (pin note at the end of after-effects.md).
Inherited members (Layer's name and enabled come from PropertyBase; an AVLayer is also a Layer) are listed once, under the object that defines them in the guide.

## Functions

| function | object | py_aep route | status | proof |
|---|---|---|---|---|
| PropertyBase.enabled | PropertyBase | `PropertyBase.enabled` (set) | render | after-effects.md:65,switching layers ... on or off; after-effects.md:88,layer style enabled flag, rendered |
| PropertyBase.name | PropertyBase | `PropertyBase.name` (set) | render | aep-decode/AGENTS.md:188,dup.name = "copy"; aep-decode/AGENTS.md:183,copy.name |
| PropertyBase.propertyType | PropertyBase | `PropertyBase.property_type` (read only) | not possible | fixed by what the property is (property, group, layer), not a setting; py_aep reads it |
| PropertyBase.selected | PropertyBase | `PropertyBase.selected` (read only) | not possible | selection is UI state; py_aep reads it only |
| PropertyBase.duplicate | PropertyBase | `PropertyBase.duplicate` (method) | unverified | py_aep writes it; no run recorded |
| PropertyBase.moveTo | PropertyBase | `PropertyBase.move_to` (method) | unverified | py_aep writes it; no run recorded |
| PropertyBase.propertyGroup | PropertyBase | `prop.parent_property` (read) | changes nothing | returns an ancestor group; no file change |
| PropertyBase.remove | PropertyBase | `PropertyBase.remove` (method) | render | aep-decode/AGENTS.md:209,Verified edits: effects removed; after-effects.md:65 |
| PropertyGroup.addProperty | PropertyGroup | `PropertyGroup.add_property` (method) | render | aep-decode/AGENTS.md:211,effects.add_property(match name); after-effects.md:59,64,effects, shape groups |
| PropertyGroup.canAddProperty | PropertyGroup | `PropertyGroup.can_add_property` (method) | changes nothing | query; no file change (aep-decode/AGENTS.md:210 calls it before add_property) |
| PropertyGroup.addVariableFontAxis | PropertyGroup | `PropertyGroup.add_variable_font_axis` (method) | unverified | py_aep writes it; no run recorded |
| PropertyGroup.property | PropertyGroup | `group[match_name]` or `group.property(...)` (read) | changes nothing | lookup by name or index; no file change |
| Property.dimensionsSeparated | Property | `Property.dimensions_separated` (set) | unverified | after-effects.md:62,the file already had separated position; setting the flag itself is not recorded |
| Property.essentialPropertySource | Property | `Property.essential_property_source` (read only) | not done | py_aep reads it only |
| Property.expression | Property | `Property.expression` (set) | render | after-effects.md:64,Writing .expression works; after-effects.md:84 |
| Property.expressionEnabled | Property | `Property.expression_enabled` (set) | unverified | py_aep writes it; no run recorded |
| Property.propertyValueType | Property | `Property.property_value_type` (read only) | not possible | fixed by the property's definition (number, colour, shape ...), not a setting; py_aep reads it |
| Property.addKey | Property | `Property.add_key` (method) | unverified | py_aep add_key; the proven route is set_value_at_time (aep-decode/AGENTS.md:198) |
| Property.addToMotionGraphicsTemplate | Property | `Property.add_to_motion_graphics_template` (method) | unverified | py_aep writes it; no run recorded |
| Property.addToMotionGraphicsTemplateAs | Property | `Property.add_to_motion_graphics_template_as` (method) | unverified | py_aep writes it; no run recorded |
| Property.canAddToMotionGraphicsTemplate | Property | `Property.can_add_to_motion_graphics_template` (method) | changes nothing | read or query; no file change |
| Property.getInputStageCycleSafeLimit | Property | none | changes nothing | reads a limit; no file change |
| Property.getSeparationFollower | Property | `Property.get_separation_follower` (method) | changes nothing | read; no file change |
| Property.isInterpolationTypeValid | Property | `Property.is_interpolation_type_valid` (method) | changes nothing | read or query; no file change |
| Property.keyInInterpolationType | Property | `prop.keyframes[i].in_interpolation_type` (read) | changes nothing | read; no file change |
| Property.keyInSpatialTangent | Property | `prop.keyframes[i].in_spatial_tangent` (read) | changes nothing | read; no file change |
| Property.keyInTemporalEase | Property | `prop.keyframes[i].in_temporal_ease` (read) | changes nothing | read; no file change |
| Property.keyLabel | Property | `prop.keyframes[i].label` (read) | changes nothing | read; no file change |
| Property.keyOutInterpolationType | Property | `prop.keyframes[i].out_interpolation_type` (read) | changes nothing | read; no file change |
| Property.keyOutSpatialTangent | Property | `prop.keyframes[i].out_spatial_tangent` (read) | changes nothing | read; no file change |
| Property.keyOutTemporalEase | Property | `prop.keyframes[i].out_temporal_ease` (read) | changes nothing | read; no file change |
| Property.keyRoving | Property | `prop.keyframes[i].roving` (read) | changes nothing | read; no file change |
| Property.keySelected | Property | none | changes nothing | read; no file change (selection is UI state) |
| Property.keySpatialAutoBezier | Property | `prop.keyframes[i].spatial_auto_bezier` (read) | changes nothing | read; no file change |
| Property.keySpatialContinuous | Property | `prop.keyframes[i].spatial_continuous` (read) | changes nothing | read; no file change |
| Property.keyTemporalAutoBezier | Property | `prop.keyframes[i].temporal_auto_bezier` (read) | changes nothing | read; no file change |
| Property.keyTemporalContinuous | Property | `prop.keyframes[i].temporal_continuous` (read) | changes nothing | read; no file change |
| Property.keyTime | Property | `prop.keyframes[i].time` (read) | changes nothing | read; no file change |
| Property.keyValue | Property | `prop.keyframes[i].value` (read) | changes nothing | read; no file change |
| Property.nearestKeyIndex | Property | `Property.nearest_key_index` (method) | changes nothing | read or query; no file change |
| Property.removeKey | Property | `Property.remove_key` (method) | unverified | py_aep remove_key; remove_all_keys is a known trap (after-effects.md:114) |
| Property.setAlternateSource | Property | `Property.alternate_source` (set) | unverified | aep-decode/AGENTS.md:285,writing a layer id into a layer parameter: untested |
| Property.setInputLayerAndStage | Property | none | not done | py_aep has no input-stage method |
| Property.setInterpolationTypeAtKey | Property | `Keyframe.in_interpolation_type`, `out_interpolation_type` (set) | render | after-effects.md:68,key.in_interpolation_type / out_interpolation_type = BEZIER |
| Property.setLabelAtKey | Property | `Keyframe.label` (set) | unverified | py_aep writes it; no run recorded |
| Property.setLayerInputStage | Property | none | not done | py_aep has no input-stage method |
| Property.setPropertyParameters | Property | `Property.property_parameters` (set) | unverified | py_aep writes it; no run recorded |
| Property.setRovingAtKey | Property | `Keyframe.roving` (set) | unverified | py_aep writes it; no run recorded |
| Property.setSelectedAtKey | Property | none | not possible | key selection is UI state; py_aep has no selected field |
| Property.setSpatialAutoBezierAtKey | Property | `Keyframe.spatial_auto_bezier` (set) | unverified | py_aep writes it; no run recorded |
| Property.setSpatialContinuousAtKey | Property | `Keyframe.spatial_continuous` (set) | unverified | py_aep writes it; no run recorded |
| Property.setSpatialTangentsAtKey | Property | `Keyframe.in_spatial_tangent`, `out_spatial_tangent` (set) | unverified | after-effects.md:121,advice to zero spatial tangents, not recorded as run |
| Property.setTemporalAutoBezierAtKey | Property | `Keyframe.temporal_auto_bezier` (set) | unverified | py_aep writes it; no run recorded |
| Property.setTemporalContinuousAtKey | Property | `Keyframe.temporal_continuous` (set) | unverified | py_aep writes it; no run recorded |
| Property.setTemporalEaseAtKey | Property | `Keyframe.in_temporal_ease`, `out_temporal_ease` (set) | render | after-effects.md:68,in_temporal_ease / out_temporal_ease = [KeyframeEase(0, influence)] |
| Property.setValue | Property | none | render | aep-decode/AGENTS.md:196,prop.value = [50, 50, 100]; aep-decode/AGENTS.md:150 |
| Property.setValueAtKey | Property | `prop.keyframes[i].value` (set) | unverified | py_aep Keyframe.value; no run recorded |
| Property.setValueAtTime | Property | `Property.set_value_at_time` (method) | render | aep-decode/AGENTS.md:198,199,set_value_at_time; after-effects.md:68 |
| Property.setValuesAtTimes | Property | `Property.set_values_at_times` (method) | unverified | py_aep writes it; no run recorded |
| Property.valueAtTime | Property | `Property.value_at_time` (method) | changes nothing | read or query; no file change |
| effect add by match name | PropertyGroup | `layer.effects.add_property(match)` | render | after-effects.md:59,344 AE effects, no seed on 0.20.0; Invert, Tint, Gaussian Blur, CC Toner rendered; aep-decode/AGENTS.md:215,Adding any effect |
| effect add from the seed | PropertyGroup | `effects_seed.load_seed`, then `add_property` | render | after-effects.md:59,CC Toner in 2026 and 2027, CC Page Turn in 2026 |
| effect parameter value | Property | `effect.property(match).value = x` | render | aep-decode/AGENTS.md:212,Gaussian Blur Blurriness = 25, rendered |

## Not done

- `Property.essentialPropertySource`: py_aep reads it only
- `Property.setInputLayerAndStage`: py_aep has no input-stage method
- `Property.setLayerInputStage`: py_aep has no input-stage method
