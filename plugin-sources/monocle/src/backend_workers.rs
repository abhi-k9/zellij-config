use zellij_tile::prelude::*;

use fuzzy_matcher::skim::SkimMatcherV2;
use fuzzy_matcher::FuzzyMatcher;
use ignore::Walk;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
use std::io::{self, BufRead};
use std::path::Path;

use crate::search_results::{ResultsOfSearch, SearchResult};
use crate::{SearchType, CURRENT_SEARCH_TERM, ROOT};

static MAX_FILE_SIZE_BYTES: u64 = 1000000;

#[derive(Default, Serialize, Deserialize)]
pub struct Search {
    search_type: SearchType,
    file_names: BTreeSet<String>,
    file_contents: BTreeMap<(String, usize), String>, // file_name, line_number, line
    last_names: Option<ResultsOfSearch>,
    last_contents: Option<ResultsOfSearch>,
}

impl Search {
    pub fn new(search_type: SearchType) -> Self {
        Search {
            search_type,
            ..Default::default()
        }
    }
    fn on_message(&mut self, message: String, _payload: String) {
        match serde_json::from_str::<MessageToSearch>(&message) {
            Ok(MessageToSearch::ScanFolder) => {
                self.scan_hd();
                post_message_to_plugin(PluginMessage::new_to_plugin(
                    &serde_json::to_string(&MessageToPlugin::DoneScanningFolder).unwrap(),
                    "",
                ));
            }
            Ok(MessageToSearch::Search) => {
                if let Some(current_search_term) = self.read_search_term_from_hd_cache() {
                    self.search(current_search_term);
                }
            }
            Err(e) => eprintln!("Failed to deserialize worker message {:?}", e),
        }
    }
    pub fn scan_hd(&mut self) {
        for result in Walk::new(ROOT) {
            if let Ok(entry) = result {
                self.add_file_entry(entry.path(), entry.metadata().ok());
            }
        }
    }
    fn search(&mut self, search_term: String) {
        // Each keystroke queues a worker message. Keep only the most recent
        // ranked page so repeated messages neither rescan nor retain every match.
        if search_term.is_empty() {
            return;
        }
        let mut matcher = SkimMatcherV2::default().use_cache(true);
        if matches!(self.search_type, SearchType::Names | SearchType::NamesAndContents)
            && self.last_names.as_ref().map(|r| &r.search_term) != Some(&search_term)
        {
            let matches = self.search_file_names(&search_term, &mut matcher);
            self.last_names = Some(ResultsOfSearch::new(search_term.clone(), matches));
        }
        if matches!(self.search_type, SearchType::Contents | SearchType::NamesAndContents)
            && self.last_contents.as_ref().map(|r| &r.search_term) != Some(&search_term)
        {
            let matches = self.search_file_contents(&search_term, &mut matcher);
            self.last_contents = Some(ResultsOfSearch::new(search_term.clone(), matches));
        }

        // A newer query already has its own message. Avoid recursive searches.
        if self.read_search_term_from_hd_cache().as_ref() != Some(&search_term) {
            return;
        }
        for (message, results) in [
            (MessageToPlugin::UpdateFileNameSearchResults, &self.last_names),
            (MessageToPlugin::UpdateFileContentsSearchResults, &self.last_contents),
        ] {
            if let Some(results) = results {
                post_message_to_plugin(PluginMessage::new_to_plugin(
                    &serde_json::to_string(&message).unwrap(),
                    &serde_json::to_string(results).unwrap(),
                ));
            }
        }
    }
    fn add_file_entry(&mut self, file_name: &Path, file_metadata: Option<std::fs::Metadata>) {
        let Ok(relative) = file_name.strip_prefix(ROOT) else { return };
        let file_path_stripped_prefix = relative.to_string_lossy().into_owned();
        if !matches!(self.search_type, SearchType::Contents) {
            self.file_names.insert(file_path_stripped_prefix.clone());
        }
        if let SearchType::NamesAndContents | SearchType::Contents = self.search_type {
            if file_metadata.map(|f| f.is_file()).unwrap_or(false) {
                if let Ok(file) = std::fs::File::open(file_name) {
                    let file_size = file
                        .metadata()
                        .map(|f| f.len())
                        .unwrap_or(MAX_FILE_SIZE_BYTES);
                    if file_size >= MAX_FILE_SIZE_BYTES {
                        return;
                    }
                    let lines = io::BufReader::with_capacity(file_size as usize, file).lines();
                    for (index, line) in lines.enumerate() {
                        match line {
                            Ok(line) => {
                                self.file_contents.insert(
                                    (file_path_stripped_prefix.clone(), index + 1),
                                    String::from_utf8_lossy(&strip_ansi_escapes::strip(line))
                                        .to_string(),
                                );
                            }
                            Err(_) => {
                                break; // probably a binary file, skip it
                            }
                        }
                    }
                }
            }
        }
    }
    fn search_file_names(
        &self,
        search_term: &str,
        matcher: &mut SkimMatcherV2,
    ) -> Vec<SearchResult> {
        let mut matches = vec![];
        for entry in &self.file_names {
            if let Some((score, indices)) = matcher.fuzzy_indices(&entry, &search_term) {
                matches.push(SearchResult::new_file_name(
                    score,
                    indices,
                    entry.to_owned(),
                ));
            }
        }
        matches
    }
    fn search_file_contents(
        &self,
        search_term: &str,
        matcher: &mut SkimMatcherV2,
    ) -> Vec<SearchResult> {
        let mut matches = vec![];
        for ((file_name, line_number), line_entry) in &self.file_contents {
            if let Some((score, indices)) = matcher.fuzzy_indices(&line_entry, &search_term) {
                matches.push(SearchResult::new_file_line(
                    score,
                    indices,
                    file_name.clone(),
                    line_entry.clone(),
                    *line_number,
                ));
            }
        }
        matches
    }
    fn read_search_term_from_hd_cache(&self) -> Option<String> {
        match std::fs::read(CURRENT_SEARCH_TERM) {
            Ok(current_search_term) => {
                Some(String::from_utf8_lossy(&current_search_term).to_string())
            }
            _ => None,
        }
    }
}

#[derive(Serialize, Deserialize)]
pub enum MessageToSearch {
    ScanFolder,
    Search,
}

#[derive(Serialize, Deserialize)]
pub enum MessageToPlugin {
    UpdateFileNameSearchResults,
    UpdateFileContentsSearchResults,
    DoneScanningFolder,
}

#[derive(Serialize, Deserialize)]
pub struct FileNameWorker {
    search: Search,
}

impl Default for FileNameWorker {
    fn default() -> Self {
        FileNameWorker {
            search: Search::new(SearchType::Names),
        }
    }
}

#[derive(Serialize, Deserialize)]
pub struct FileContentsWorker {
    search: Search,
}

impl Default for FileContentsWorker {
    fn default() -> Self {
        FileContentsWorker {
            search: Search::new(SearchType::Contents),
        }
    }
}

impl<'de> ZellijWorker<'de> for FileNameWorker {
    fn on_message(&mut self, message: String, payload: String) {
        self.search.on_message(message, payload);
    }
}

impl<'de> ZellijWorker<'de> for FileContentsWorker {
    fn on_message(&mut self, message: String, payload: String) {
        self.search.on_message(message, payload);
    }
}
