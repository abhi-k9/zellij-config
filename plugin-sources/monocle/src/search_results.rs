use serde::{Deserialize, Serialize};
use unicode_width::{UnicodeWidthStr, UnicodeWidthChar};

use crate::ui::{
    bold, styled_text, styled_text_background, styled_text_foreground, underline, GRAY_LIGHT,
    GREEN, ORANGE,
};

#[derive(Serialize, Deserialize, Debug, Clone)]
pub struct ResultsOfSearch {
    pub search_term: String,
    pub search_results: Vec<SearchResult>,
}

impl ResultsOfSearch {
    pub fn new(search_term: String, mut search_results: Vec<SearchResult>) -> Self {
        search_results.sort_by_key(|entry| std::cmp::Reverse(entry.score()));
        search_results.truncate(100);
        search_results.shrink_to_fit();
        ResultsOfSearch { search_term, search_results }
    }
}

#[derive(Serialize, Deserialize, Debug, Clone)]
pub enum SearchResult {
    File {
        path: String,
        score: i64,
        indices: Vec<usize>,
    },
    LineInFile {
        path: String,
        line: String,
        line_number: usize,
        score: i64,
        indices: Vec<usize>,
    },
}

impl SearchResult {
    pub fn new_file_name(score: i64, indices: Vec<usize>, path: String) -> Self {
        SearchResult::File {
            path,
            score,
            indices,
        }
    }
    pub fn new_file_line(
        score: i64,
        indices: Vec<usize>,
        path: String,
        line: String,
        line_number: usize,
    ) -> Self {
        SearchResult::LineInFile {
            path,
            score,
            indices,
            line,
            line_number,
        }
    }
    pub fn score(&self) -> i64 {
        match self {
            SearchResult::File { score, .. } => *score,
            SearchResult::LineInFile { score, .. } => *score,
        }
    }
    pub fn rendered_height(&self) -> usize {
        match self {
            SearchResult::File { .. } => 1,
            SearchResult::LineInFile { .. } => 2,
        }
    }
    pub fn is_same_entry(&self, other: &Self) -> bool {
        match (&self, other) {
            (
                SearchResult::File { path: my_path, .. },
                SearchResult::File {
                    path: other_path, ..
                },
            ) => my_path == other_path,
            (
                SearchResult::LineInFile {
                    path: my_path,
                    line_number: my_line_number,
                    ..
                },
                SearchResult::LineInFile {
                    path: other_path,
                    line_number: other_line_number,
                    ..
                },
            ) => my_path == other_path && my_line_number == other_line_number,
            _ => false,
        }
    }
    pub fn render(
        &self,
        max_width: usize,
        is_selected: bool,
        is_below_search_result: bool,
    ) -> String {
        let max_width = max_width.saturating_sub(4); // for the UI left line separator
        match self {
            SearchResult::File { path, indices, .. } => self.render_file_result(
                path,
                indices,
                is_selected,
                is_below_search_result,
                max_width,
            ),
            SearchResult::LineInFile {
                path,
                line,
                line_number,
                indices,
                ..
            } => self.render_line_in_file_result(
                path,
                line,
                *line_number,
                indices,
                is_selected,
                is_below_search_result,
                max_width,
            ),
        }
    }
    fn render_file_result(
        &self,
        path: &str,
        indices: &[usize],
        is_selected: bool,
        is_below_search_result: bool,
        max_width: usize,
    ) -> String {
        if is_selected {
            let line = self.render_line_with_indices(
                path,
                indices,
                max_width.saturating_sub(3),
                Some(GREEN),
            );
            let selection_arrow = styled_text_foreground(ORANGE, "┌>");
            format!("{} {}", selection_arrow, line)
        } else {
            let line_prefix = if is_below_search_result { "│ " } else { "  " };
            let line =
                self.render_line_with_indices(path, indices, max_width.saturating_sub(3), None);
            format!("{} {}", line_prefix, line)
        }
    }
    fn render_line_in_file_result(
        &self,
        path: &str,
        line: &str,
        line_number: usize,
        indices: &[usize],
        is_selected: bool,
        is_below_search_result: bool,
        max_width: usize,
    ) -> String {
        let line_number_prefix_text = format!("└ {} ", line_number);
        let max_width_of_line_in_file = max_width
            .saturating_sub(3)
            .saturating_sub(line_number_prefix_text.width());
        if is_selected {
            let file_name_line = self.render_line_with_indices(
                path,
                &[],
                max_width.saturating_sub(3),
                Some(GREEN),
            );
            let line_in_file = self.render_line_with_indices(
                line,
                indices,
                max_width_of_line_in_file,
                Some(GREEN),
            );
            let line_number_prefix = styled_text_foreground(GREEN, &bold(&line_number_prefix_text));
            format!(
                "{} {}\n│  {}{}",
                styled_text_foreground(ORANGE, "┌>"),
                file_name_line,
                line_number_prefix,
                line_in_file
            )
        } else {
            let file_name_line =
                self.render_line_with_indices(path, &[], max_width.saturating_sub(3), None);
            let line_in_file =
                self.render_line_with_indices(line, indices, max_width_of_line_in_file, None);
            let line_number_prefix = bold(&line_number_prefix_text);
            let line_prefix = if is_below_search_result { "│ " } else { "  " };
            format!(
                "{} {}\n{} {}{}",
                line_prefix, file_name_line, line_prefix, line_number_prefix, line_in_file
            )
        }
    }
    fn render_line_with_indices(
        &self,
        line_to_render: &str,
        indices: &[usize],
        max_width: usize,
        foreground_color: Option<u8>,
    ) -> String {
        let non_index_character_style = |c: &str| match foreground_color {
            Some(foreground_color) => styled_text_foreground(foreground_color, &bold(c)),
            None => bold(c),
        };
        let index_character_style = |c: &str| match foreground_color {
            Some(foreground_color) => {
                styled_text(foreground_color, GRAY_LIGHT, &bold(&underline(c)))
            }
            None => styled_text_background(GRAY_LIGHT, &bold(&underline(c))),
        };

        // Matcher indices count characters. Only the viewport budget is in
        // terminal columns. Start near the first match even for very long lines.
        let safe_char = |c: char| if c.is_control() { ' ' } else { c };
        let width = |c: char| safe_char(c).width().unwrap_or(0);
        let first = indices.first().copied().unwrap_or(0);
        let prefix_end = line_to_render.char_indices().nth(first)
            .map(|(offset, _)| offset).unwrap_or(line_to_render.len());
        let (prefix, suffix) = line_to_render.split_at(prefix_end);
        let suffix_width: usize = suffix.chars().map(width).sum();
        let fits = suffix_width <= max_width
            && prefix.chars().map(width).sum::<usize>() <= max_width - suffix_width;
        let context = if fits {
            max_width
        } else {
            max_width.saturating_sub(suffix_width + 2).max(max_width / 3)
        };
        let mut start = first;
        let mut before = 0;
        for c in prefix.chars().rev() {
            if before + width(c) > context {
                break;
            }
            before += width(c);
            start -= 1;
        }

        // Reserve the truncation markers only when the corresponding side
        // is clipped. Avoid recursive retries for long queries in narrow panes.
        let left = if start > 0 && max_width >= 6 { ".." } else { "" };
        let available = max_width - left.len();
        let right = if before + suffix_width > available && available >= 6 { ".." } else { "" };
        let mut remaining = available - right.len();
        let mut visible = String::new();
        if !left.is_empty() {
            visible.push_str(&non_index_character_style(left));
        }
        for (i, c) in line_to_render.chars().enumerate().skip(start) {
            let columns = width(c);
            if columns > remaining {
                break;
            }
            remaining -= columns;
            let text = safe_char(c).to_string();
            if indices.binary_search(&i).is_ok() {
                visible.push_str(&index_character_style(&text));
            } else {
                visible.push_str(&non_index_character_style(&text));
            }
        }
        if !right.is_empty() {
            visible.push_str(&non_index_character_style(right));
        }
        visible
    }
}
