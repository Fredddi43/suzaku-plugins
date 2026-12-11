//! Batch Tag Cleanup: strips retired tags from the selection and marks what it cleaned.
//!
//! Runs inside Suzaku's WebAssembly sandbox, which has no file access, so the rule set in
//! `rules.json` is compiled into the module. Edit `rules.json`, then rebuild with
//! `tools/build_wasm.sh`.
//!
//! Suzaku's state snapshot has no per-item tags, so the plugin only ever REMOVES tags
//! (removing a tag an item lacks does nothing) plus adds the optional mark tag. It never sends
//! `item_ids`: the snapshot lists at most 64 selected ids, while an action without `item_ids`
//! applies to the whole live selection.

use serde_json::{Value, json};

const RULES_JSON: &str = include_str!("../rules.json");

/// Shorter names are too likely to hit an unrelated tag through Suzaku's prefix fallback.
const MIN_TAG_LEN: usize = 4;

/// Rules after normalization, with the reasons any entry was dropped.
#[derive(Debug, Default)]
pub struct Rules {
    pub remove: Vec<String>,
    pub mark: String,
    pub dropped: Vec<String>,
    pub error: Option<String>,
}

/// Trims whitespace and leading `#`, and collapses inner whitespace runs to one space.
pub fn normalize(raw: &str) -> String {
    raw.trim()
        .trim_start_matches('#')
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ")
}

pub fn parse_rules(raw: &str) -> Rules {
    let parsed: Value = match serde_json::from_str(raw) {
        Ok(v) => v,
        Err(err) => {
            return Rules { error: Some(format!("rules.json is not valid JSON: {err}")), ..Rules::default() };
        }
    };
    let Some(obj) = parsed.as_object() else {
        return Rules { error: Some("rules.json must be a JSON object".to_string()), ..Rules::default() };
    };
    let mark = normalize(obj.get("mark_tag").and_then(Value::as_str).unwrap_or(""));
    let mark_lower = mark.to_lowercase();
    let mut rules = Rules { mark, ..Rules::default() };
    let entries = obj.get("remove").and_then(Value::as_array).cloned().unwrap_or_default();
    let mut seen: Vec<String> = Vec::new();
    for entry in entries {
        let Some(text) = entry.as_str() else {
            rules.dropped.push(format!("{entry} (not a string)"));
            continue;
        };
        let tag = normalize(text);
        let lower = tag.to_lowercase();
        if tag.is_empty() {
            continue;
        }
        if seen.contains(&lower) {
            rules.dropped.push(format!("{tag} (duplicate)"));
            continue;
        }
        seen.push(lower.clone());
        if tag.chars().count() < MIN_TAG_LEN {
            rules.dropped.push(format!("{tag} (shorter than {MIN_TAG_LEN})"));
        } else if !mark_lower.is_empty() && mark_lower.starts_with(&lower) {
            rules.dropped.push(format!("{tag} (prefix of the mark tag)"));
        } else {
            rules.remove.push(tag);
        }
    }
    rules
}

fn selected_count(state: &Value) -> u64 {
    match state.get("selected_count").and_then(Value::as_u64) {
        Some(n) => n,
        None => state.get("selected_ids").and_then(Value::as_array).map_or(0, |a| a.len() as u64),
    }
}

fn list(tags: &[String], max: usize) -> String {
    let mut s = tags.iter().take(max).cloned().collect::<Vec<_>>().join(", ");
    if tags.len() > max {
        s.push_str(&format!(" and {} more", tags.len() - max));
    }
    s
}

fn reply(toast: String, actions: Vec<Value>) -> String {
    json!({ "toast": toast, "actions": actions }).to_string()
}

pub fn handle_with_rules(input: &[u8], rules: &Rules) -> String {
    let request: Value = serde_json::from_slice(input).unwrap_or(Value::Null);
    let action = request.get("action_id").and_then(Value::as_str).unwrap_or("preview-rules");
    let state = request.get("state").cloned().unwrap_or(Value::Null);
    let count = selected_count(&state);

    if let Some(err) = &rules.error {
        return reply(format!("Tag cleanup: {err}"), Vec::new());
    }
    match action {
        "preview-rules" => {
            let mut toast = format!("Tag cleanup preview for {count} selected item(s): ");
            if rules.remove.is_empty() {
                toast.push_str("no tags to remove");
            } else {
                toast.push_str(&format!("remove {} tag(s) ({})", rules.remove.len(), list(&rules.remove, 6)));
            }
            if !rules.mark.is_empty() {
                toast.push_str(&format!(", then mark with '{}'", rules.mark));
            }
            if !rules.dropped.is_empty() {
                toast.push_str(&format!(" · ignored rules: {}", list(&rules.dropped, 4)));
            }
            if count == 0 {
                toast.push_str(" · select items before applying");
            }
            reply(toast, Vec::new())
        }
        "apply-rules" | "mark-cleaned" => {
            if count == 0 {
                return reply("Tag cleanup: select one or more items first".to_string(), Vec::new());
            }
            let remove = if action == "apply-rules" { rules.remove.clone() } else { Vec::new() };
            let add: Vec<String> = if rules.mark.is_empty() { Vec::new() } else { vec![rules.mark.clone()] };
            if remove.is_empty() && add.is_empty() {
                return reply("Tag cleanup: rules.json has nothing to apply".to_string(), Vec::new());
            }
            let mut step = json!({ "type": "mutate_items", "add_tags": add });
            if !remove.is_empty() {
                step["remove_tags"] = json!(remove);
            }
            reply(format!("Tag cleanup applied to {count} item(s)"), vec![step])
        }
        "show-cleaned" => {
            if rules.mark.is_empty() {
                return reply("Tag cleanup: rules.json sets no mark tag to filter by".to_string(), Vec::new());
            }
            reply(
                format!("Items tagged '{}'", rules.mark),
                vec![
                    json!({ "type": "navigate", "target": "all" }),
                    json!({ "type": "clear_filters" }),
                    json!({ "type": "set_sort", "key": "modified", "dir": "desc" }),
                    json!({ "type": "set_filter", "add_tags": [rules.mark] }),
                ],
            )
        }
        other => reply(
            format!("Tag cleanup: unknown action `{other}` (known: preview-rules, apply-rules, mark-cleaned, show-cleaned)"),
            Vec::new(),
        ),
    }
}

/// Runs one request against the compiled-in rules. Never panics.
pub fn handle(input: &[u8]) -> String {
    handle_with_rules(input, &parse_rules(RULES_JSON))
}

#[cfg(target_arch = "wasm32")]
mod abi {
    //! Suzaku WASM plugin ABI v1.
    use std::alloc::{Layout, alloc, dealloc};

    #[unsafe(no_mangle)]
    pub extern "C" fn suzaku_alloc(len: i32) -> i32 {
        match Layout::from_size_align(len.max(1) as usize, 1) {
            Ok(layout) => unsafe { alloc(layout) as i32 },
            Err(_) => 0,
        }
    }

    /// # Safety
    /// `ptr`/`len` must come from `suzaku_alloc`.
    #[unsafe(no_mangle)]
    pub unsafe extern "C" fn suzaku_dealloc(ptr: i32, len: i32) {
        if ptr == 0 {
            return;
        }
        if let Ok(layout) = Layout::from_size_align(len.max(1) as usize, 1) {
            unsafe { dealloc(ptr as *mut u8, layout) }
        }
    }

    /// # Safety
    /// `ptr..ptr+len` must be a buffer the host filled after calling `suzaku_alloc(len)`.
    #[unsafe(no_mangle)]
    pub unsafe extern "C" fn suzaku_run(ptr: i32, len: i32) -> i64 {
        let input = if ptr == 0 || len <= 0 {
            &[][..]
        } else {
            unsafe { std::slice::from_raw_parts(ptr as *const u8, len as usize) }
        };
        let output = super::handle(input);
        let out_ptr = suzaku_alloc(output.len() as i32);
        if out_ptr == 0 {
            return 0;
        }
        unsafe { std::ptr::copy_nonoverlapping(output.as_ptr(), out_ptr as *mut u8, output.len()) };
        ((out_ptr as u32 as i64) << 32) | output.len() as u32 as i64
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn run(rules: &str, action: &str, selected: u64) -> Value {
        let req = json!({ "action_id": action, "state": { "selected_count": selected } });
        serde_json::from_str(&handle_with_rules(req.to_string().as_bytes(), &parse_rules(rules))).unwrap()
    }

    #[test]
    fn normalizes_and_guards_rules() {
        let r = parse_rules(r##"{"remove": ["  #old  tag ", "old tag", "wip", "tags", 3], "mark_tag": "tags-cleaned"}"##);
        assert_eq!(r.remove, vec!["old tag"]);
        assert_eq!(r.dropped.len(), 4);
        assert_eq!(r.mark, "tags-cleaned");
    }

    #[test]
    fn apply_never_sends_item_ids_and_adds_only_mark() {
        let out = run(r#"{"remove": ["temp-import"], "mark_tag": "done-tag"}"#, "apply-rules", 200);
        let step = &out["actions"][0];
        assert!(step.get("item_ids").is_none());
        assert_eq!(step["add_tags"], json!(["done-tag"]));
        assert_eq!(step["remove_tags"], json!(["temp-import"]));
    }

    #[test]
    fn empty_selection_changes_nothing() {
        let out = run(r#"{"remove": ["temp-import"], "mark_tag": "x-mark"}"#, "apply-rules", 0);
        assert!(out["actions"].as_array().unwrap().is_empty());
    }

    #[test]
    fn shipped_rules_parse() {
        let r = parse_rules(RULES_JSON);
        assert!(r.error.is_none());
        assert!(!r.remove.is_empty());
    }
}
