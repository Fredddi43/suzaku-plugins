//! Library Stats: reads Suzaku's live state snapshot and reports on the current view.
//!
//! Runs inside Suzaku's WebAssembly sandbox (no imports, no files, no network). Suzaku passes
//! `{"plugin_id", "action_id", "state"}` and applies the returned `{"toast", "actions"}`.
//! Report actions return no `actions`, because Suzaku replaces the toast with the message of
//! each action it runs.

use serde_json::{Value, json};

/// Snapshot keys Suzaku fills with Rust `Debug` names (`AllItems`, `CreatedAt`, ...). They are
/// shown as-is with the words split apart, never matched against a fixed list.
fn words(debug_name: &str) -> String {
    let mut out = String::new();
    for (i, ch) in debug_name.chars().enumerate() {
        if i > 0 && ch.is_ascii_uppercase() {
            out.push(' ');
        }
        out.push(ch);
    }
    out
}

/// `48213` -> `48,213`.
fn grouped(n: u64) -> String {
    let digits = n.to_string();
    let mut out = String::new();
    for (i, ch) in digits.chars().enumerate() {
        if i > 0 && (digits.len() - i) % 3 == 0 {
            out.push(',');
        }
        out.push(ch);
    }
    out
}

/// Share of `part` in `whole` with one decimal, using integer math only.
fn share(part: u64, whole: u64) -> String {
    if whole == 0 {
        return "0%".to_string();
    }
    let per_mille = (part.min(whole) * 1000 + whole / 2) / whole;
    format!("{}.{}%", per_mille / 10, per_mille % 10)
}

fn plural(n: u64, one: &str, many: &str) -> String {
    format!("{} {}", grouped(n), if n == 1 { one } else { many })
}

/// Typed, forgiving view over the snapshot. Missing or mistyped keys read as empty.
struct Snapshot<'a>(&'a Value);

impl Snapshot<'_> {
    fn u64(&self, key: &str) -> u64 {
        self.0.get(key).and_then(Value::as_u64).unwrap_or(0)
    }
    fn str(&self, key: &str) -> &str {
        self.0.get(key).and_then(Value::as_str).unwrap_or("")
    }
    fn bool(&self, key: &str) -> bool {
        self.0.get(key).and_then(Value::as_bool).unwrap_or(false)
    }
    fn section(&self, key: &str) -> Snapshot<'_> {
        Snapshot(self.0.get(key).unwrap_or(&Value::Null))
    }
    fn ids(&self) -> Vec<u64> {
        self.0
            .get("selected_ids")
            .and_then(Value::as_array)
            .map(|a| a.iter().filter_map(Value::as_u64).collect())
            .unwrap_or_default()
    }
    fn selected_count(&self) -> u64 {
        match self.0.get("selected_count").and_then(Value::as_u64) {
            Some(n) => n,
            None => self.ids().len() as u64,
        }
    }
    fn focused(&self) -> Option<u64> {
        self.0.get("selected_item").and_then(Value::as_u64)
    }
    fn library(&self) -> &str {
        match self.str("library_name") {
            "" => "Library",
            name => name,
        }
    }
    fn folder_label(&self) -> Option<String> {
        let folder = self.0.get("active_folder")?;
        if folder.is_null() {
            return None;
        }
        let path: Vec<&str> = folder
            .get("path")
            .and_then(Value::as_array)
            .map(|p| p.iter().filter_map(Value::as_str).collect())
            .unwrap_or_default();
        if !path.is_empty() {
            return Some(path.join(" › "));
        }
        folder.get("name").and_then(Value::as_str).map(str::to_string)
    }
}

/// Every active narrowing criterion, as short human-readable labels.
fn active_filters(state: &Snapshot) -> Vec<String> {
    let f = state.section("filters");
    let mut out = Vec::new();
    if f.bool("trash_view") {
        out.push("trash view".to_string());
    }
    if f.bool("untagged_only") {
        out.push("untagged only".to_string());
    }
    if f.bool("unsorted_only") {
        out.push("unsorted only".to_string());
    }
    if f.bool("favourite_only") {
        out.push("favourites".to_string());
    }
    if f.bool("unseen_only") {
        out.push("unseen".to_string());
    }
    let rating = f.u64("min_rating");
    if rating > 0 {
        out.push(format!("≥{rating}★"));
    }
    match f.str("color") {
        "" => {}
        c => out.push(format!("color {}", c.to_lowercase())),
    }
    match f.str("orientation") {
        "" => {}
        o => out.push(o.to_lowercase()),
    }
    let exts: Vec<&str> = f
        .0
        .get("extensions")
        .and_then(Value::as_array)
        .map(|a| a.iter().filter_map(Value::as_str).collect())
        .unwrap_or_default();
    if !exts.is_empty() {
        out.push(format!(".{}", exts.join("/.")));
    }
    let tags = f.u64("tag_predicates");
    if tags > 0 {
        out.push(plural(tags, "tag rule", "tag rules"));
    }
    out
}

fn search_query(state: &Snapshot) -> Option<String> {
    let q = state.str("search_query").trim();
    (!q.is_empty()).then(|| q.to_string())
}

fn summarize_view(state: &Snapshot) -> Value {
    let total = state.u64("total_items");
    let matching = state.u64("matching_items");
    let mut parts = vec![format!(
        "{}: {} of {} items ({})",
        state.library(),
        grouped(matching),
        grouped(total),
        share(matching, total)
    )];
    let view = state.str("active_view");
    if !view.is_empty() {
        parts.push(words(view));
    }
    if let Some(folder) = state.folder_label() {
        parts.push(format!("folder {folder}"));
    }
    if let Some(q) = search_query(state) {
        parts.push(format!("search \"{q}\""));
    }
    let filters = active_filters(state);
    parts.push(if filters.is_empty() {
        "no filters".to_string()
    } else {
        format!("filters: {}", filters.join(", "))
    });
    let selected = state.selected_count();
    if selected > 0 {
        parts.push(format!("{} selected", grouped(selected)));
    }
    let sort = state.str("sort_key");
    if !sort.is_empty() {
        let dir = state.str("sort_dir").to_lowercase();
        parts.push(format!("sorted by {} {dir}", words(sort).to_lowercase()).trim_end().to_string());
    }
    let layout = state.str("layout_mode");
    if !layout.is_empty() {
        let cols = state.u64("grid_columns");
        let mut l = words(layout).to_lowercase();
        if cols > 0 {
            l.push_str(&format!(", {cols} columns"));
        }
        parts.push(l);
    }
    json!({ "toast": parts.join(" · "), "actions": [] })
}

fn filter_report(state: &Snapshot) -> Value {
    let total = state.u64("total_items");
    let matching = state.u64("matching_items");
    let mut narrowing = active_filters(state);
    if let Some(q) = search_query(state) {
        narrowing.insert(0, format!("search \"{q}\""));
    }
    if let Some(folder) = state.folder_label() {
        narrowing.insert(0, format!("folder {folder}"));
    }
    let toast = if narrowing.is_empty() {
        format!(
            "No filters, search or folder narrow the view: showing all {} items",
            grouped(matching.max(total))
        )
    } else {
        let hidden = total.saturating_sub(matching);
        let numbered: Vec<String> = narrowing
            .iter()
            .enumerate()
            .map(|(i, f)| format!("{}) {f}", i + 1))
            .collect();
        let mut t = format!(
            "{} active: {} · {} of {} items left ({}), {} hidden",
            plural(narrowing.len() as u64, "criterion", "criteria"),
            numbered.join(" "),
            grouped(matching),
            grouped(total),
            share(matching, total),
            grouped(hidden)
        );
        if state.section("filters").bool("trash_view") {
            t.push_str(" · trash view shows deleted items only");
        }
        if matching == 0 {
            t.push_str(" · nothing matches; run Fix Empty View");
        }
        t
    };
    json!({ "toast": toast, "actions": [] })
}

fn selection_report(state: &Snapshot) -> Value {
    let count = state.selected_count();
    if count == 0 && state.focused().is_none() {
        return json!({ "toast": "Nothing is selected", "actions": [] });
    }
    let ids = state.ids();
    let mut parts = vec![format!(
        "{} of {} visible items selected ({})",
        grouped(count),
        grouped(state.u64("matching_items")),
        share(count, state.u64("matching_items"))
    )];
    if let Some(focus) = state.focused() {
        parts.push(format!("focused #{focus}"));
    }
    if let (Some(lo), Some(hi)) = (ids.iter().min(), ids.iter().max()) {
        let span = if lo == hi { format!("id #{lo}") } else { format!("ids #{lo}–#{hi}") };
        if count > ids.len() as u64 {
            parts.push(format!("{span} among the first {} reported", ids.len()));
        } else {
            parts.push(span);
        }
    }
    let viewer = state.section("viewer");
    if viewer.bool("open") {
        let mut v = "viewer open".to_string();
        if viewer.bool("fullscreen") {
            v.push_str(", fullscreen");
        }
        if viewer.bool("loupe_active") {
            v.push_str(", loupe on");
        }
        parts.push(v);
    }
    json!({ "toast": parts.join(" · "), "actions": [] })
}

fn widen_empty_view(state: &Snapshot) -> Value {
    let matching = state.u64("matching_items");
    let total = state.u64("total_items");
    let has_state = state.0.get("matching_items").is_some();
    if !has_state {
        return json!({ "toast": "No view state received; nothing changed", "actions": [] });
    }
    if matching > 0 {
        return json!({
            "toast": format!("The view shows {} items; nothing to fix", grouped(matching)),
            "actions": []
        });
    }
    if total == 0 {
        return json!({ "toast": "The library is empty; import something first", "actions": [] });
    }
    let mut actions = Vec::new();
    if search_query(state).is_some() {
        actions.push(json!({ "type": "set_search", "query": "" }));
    }
    actions.push(json!({ "type": "navigate", "target": "all" }));
    actions.push(json!({ "type": "clear_filters" }));
    json!({
        "toast": format!("Empty view widened back to all {} items", grouped(total)),
        "actions": actions
    })
}

fn open_selection(state: &Snapshot) -> Value {
    let ids = state.ids();
    let count = state.selected_count();
    if count == 2 && ids.len() == 2 {
        return json!({
            "toast": format!("Comparing #{} and #{}", ids[0], ids[1]),
            "actions": [
                { "type": "viewer", "action": "compare", "item_id": ids[0], "compare_item_id": ids[1] }
            ]
        });
    }
    match state.focused().or_else(|| ids.first().copied()) {
        Some(id) => json!({
            "toast": format!("Opening #{id}"),
            "actions": [{ "type": "viewer", "action": "open", "item_id": id }]
        }),
        None => json!({ "toast": "Select an item first", "actions": [] }),
    }
}

/// Runs one request. Never panics: bad input produces an explanatory toast.
pub fn handle(input: &[u8]) -> String {
    let request: Value = serde_json::from_slice(input).unwrap_or(Value::Null);
    let action = request.get("action_id").and_then(Value::as_str).unwrap_or("");
    let empty = Value::Object(Default::default());
    let state = Snapshot(request.get("state").filter(|s| s.is_object()).unwrap_or(&empty));
    let out = match action {
        "summarize-view" => summarize_view(&state),
        "filter-report" => filter_report(&state),
        "selection-report" => selection_report(&state),
        "widen-empty-view" => widen_empty_view(&state),
        "open-selection" => open_selection(&state),
        other => json!({
            "toast": format!(
                "Library Stats: unknown action `{other}` (known: summarize-view, filter-report, selection-report, widen-empty-view, open-selection)"
            ),
            "actions": []
        }),
    };
    out.to_string()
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

    fn run(action: &str, state: Value) -> Value {
        let req = json!({ "plugin_id": "library-stats-exporter", "action_id": action, "state": state });
        serde_json::from_str(&handle(req.to_string().as_bytes())).unwrap()
    }

    #[test]
    fn formats_numbers() {
        assert_eq!(grouped(48213), "48,213");
        assert_eq!(grouped(999), "999");
        assert_eq!(share(1290, 48213), "2.7%");
        assert_eq!(words("CreatedAt"), "Created At");
    }

    #[test]
    fn widen_only_acts_on_empty_views() {
        let full = run("widen-empty-view", json!({ "matching_items": 5, "total_items": 9 }));
        assert!(full["actions"].as_array().unwrap().is_empty());
        let empty = run(
            "widen-empty-view",
            json!({ "matching_items": 0, "total_items": 9, "search_query": "cat" }),
        );
        assert_eq!(empty["actions"].as_array().unwrap().len(), 3);
    }

    #[test]
    fn garbage_input_is_safe() {
        let out: Value = serde_json::from_str(&handle(b"\xff not json")).unwrap();
        assert!(out["toast"].as_str().unwrap().contains("unknown action"));
    }
}
