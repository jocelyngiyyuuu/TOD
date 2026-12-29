// Linux only. Preserve os.walk order so ties have Python's stable ordering.
use std::collections::HashSet;
use std::ffi::OsStr;
use std::fs;
use std::io::{self, Read, Write};
use std::os::unix::{ffi::OsStrExt, fs::MetadataExt};
use std::path::PathBuf;

struct Entry {
    path: PathBuf,
    modified: f64,
    folder: bool,
}

fn retain_recent(rows: &mut Vec<Entry>, limit: usize) {
    rows.sort_by(|a, b| b.modified.total_cmp(&a.modified));
    rows.truncate(limit);
}

fn main() -> io::Result<()> {
    let mut args = std::env::args().skip(1);
    let kind = args.next().ok_or(io::ErrorKind::InvalidInput)?;
    let limit = args.next().and_then(|v| v.parse::<usize>().ok())
        .filter(|v| (1..=100).contains(v)).ok_or(io::ErrorKind::InvalidInput)?;
    let mut data = Vec::new();
    io::stdin().read_to_end(&mut data)?;
    let mut fields = data.split(|&b| b == 0).map(OsStr::from_bytes);
    let skip: HashSet<_> = fields.by_ref().take_while(|f| !f.is_empty()).collect();
    let mut stack: Vec<PathBuf> = fields.filter(|f| !f.is_empty()).map(PathBuf::from).collect();
    stack.reverse();
    let mut rows = Vec::new();
    while let Some(dir) = stack.pop() {
        let Ok(entries) = fs::read_dir(dir) else { continue };
        let mut dirs = Vec::new();
        let mut files = Vec::new();
        for entry in entries {
            let entry = entry?;
            let ty = entry.file_type()?;
            let path = entry.path();
            let folder = ty.is_dir() || (ty.is_symlink() && path.is_dir());
            if folder {
                if !skip.contains(entry.file_name().as_os_str()) {
                    dirs.push((path, !ty.is_symlink()));
                }
            } else if kind != "folder" {
                files.push(path);
            }
        }
        // Descend into real directories only, in original filesystem order.
        stack.extend(dirs.iter().rev().filter(|v| v.1).map(|v| v.0.clone()));
        let folders = dirs.into_iter().map(|(p, _)| (p, true));
        for (path, folder) in folders.chain(files.into_iter().map(|p| (p, false))) {
            if kind != "any" && kind != if folder { "folder" } else { "file" } {
                continue;
            }
            let Ok(meta) = fs::metadata(&path) else { continue };
            let modified = meta.mtime() as f64 + meta.mtime_nsec() as f64 / 1e9;
            rows.push(Entry { path, modified, folder });
            if rows.len() >= 4 * limit {
                retain_recent(&mut rows, limit);
            }
        }
    }
    retain_recent(&mut rows, limit);
    let mut out = io::BufWriter::new(io::stdout().lock());
    for row in rows {
        out.write_all(&[row.folder as u8])?;
        out.write_all(&row.modified.to_le_bytes())?;
        out.write_all(row.path.as_os_str().as_bytes())?;
        out.write_all(&[0])?;
    }
    out.flush()
}
