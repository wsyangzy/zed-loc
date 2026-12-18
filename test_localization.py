import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import extract
import replace


ROOT = Path(__file__).resolve().parent


class LocalizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.translations = json.loads((ROOT / "zh.json").read_text(encoding="utf-8"))

    def translate(self, path, source):
        source, _ = replace.normalize_source_strings(path, source)
        return replace.apply_replacements(source, self.translations[path])[0]

    def test_exact_literals_preserve_commands_and_action_identifiers(self):
        source = (
            '.action("Fetch From", git::FetchFrom.boxed_clone())\n'
            '.action("Pull (Rebase)", git::PullRebase.boxed_clone())\n'
            '.action("Push To", git::PushTo.boxed_clone())\n'
            'let command = "git push --set-upstream";'
        )
        translated = self.translate("zed/crates/git_ui/src/git_ui.rs", source)
        self.assertIn('"从指定远程获取"', translated)
        self.assertIn('"拉取并变基"', translated)
        self.assertIn('"推送到指定远程"', translated)
        for identifier in ["git::FetchFrom", "git::PullRebase", "git::PushTo"]:
            self.assertIn(identifier, translated)
        self.assertIn('"git push --set-upstream"', translated)

    def test_commit_menu_is_translated_in_both_locations(self):
        source = '"Amend"; "Signoff"; "Skip Hooks"; "git commit --no-verify"'
        for filename in ["git_panel.rs", "commit_modal.rs"]:
            with self.subTest(filename=filename):
                translated = self.translate("zed/crates/git_ui/src/" + filename, source)
                self.assertIn('"修改上次提交"', translated)
                self.assertIn('"添加签署声明"', translated)
                self.assertIn('"跳过 Git 钩子"', translated)
                self.assertIn('"git commit --no-verify"', translated)

    def test_outline_and_dynamic_dock_labels(self):
        path = "zed/crates/outline_panel/src/outline_panel.rs"
        translated = self.translate(path, '"Search buffer symbols…"; "Toggle Panel With"')
        self.assertIn('"搜索缓冲区符号…"', translated)
        self.assertIn('"切换面板快捷键"', translated)
        path = "zed/crates/workspace/src/dock.rs"
        translated = self.translate(
            path,
            'format!("Close {} Dock", dock.position.label()); '
            'format!("Dock {}", position.label()); '
            '"Left"; "Bottom"; "Right"; dispatch_context.add("Dock");',
        )
        self.assertIn('format!("关闭{}停靠栏", dock.position.label())', translated)
        for label in ["左侧", "底部", "右侧"]:
            self.assertIn(json.dumps(label, ensure_ascii=False), translated)
        self.assertIn('dispatch_context.add("Dock")', translated)

    def test_escaped_rust_literals_and_case_sensitive_keys(self):
        path = "zed/crates/settings_ui/src/pages/external_agents_page.rs"
        translated = self.translate(path, r'Label::new("An agent named \"{}\" already exists.")')
        self.assertIn('"已存在名为“{}”的智能体。"', translated)
        translated, count = replace.apply_replacements(
            '"Open threads sidebar"; "Open Threads Sidebar"; "open threads sidebar"',
            self.translations["zed/crates/workspace/src/status_bar.rs"],
        )
        self.assertEqual(count, 2)
        self.assertIn('"open threads sidebar"', translated)
        unchanged, count = replace.apply_replacements('"Vim"', {"Vim": "Vim"})
        self.assertEqual((unchanged, count), ('"Vim"', 0))

    def test_diagnostics_plurals_apply_to_an_english_checkout(self):
        path = "zed/crates/diagnostics/src/items.rs"
        source = (
            'parts.push(format!("{errors} error{}", if errors == 1 { "" } else { "s" }));\n'
            'parts.push(format!("{warnings} warning{}", if warnings == 1 { "" } else { "s" }));'
        )
        prepared, count = replace.normalize_source_strings(path, source)
        self.assertEqual(count, 2)
        translated = self.translate(path, prepared)
        self.assertIn('format!("{errors} 个错误")', translated)
        self.assertIn('format!("{warnings} 个警告")', translated)
        self.assertNotIn('"s"', translated)
        self.assertEqual(self.translate(path, translated), translated)

    def test_conflict_plurals_keep_method_call_on_entire_expression(self):
        path = "zed/crates/git_ui/src/conflict_view.rs"
        source = (
            'let message: SharedString = format!("Resolve Merge Conflict{} with Agent", '
            'if file_count == 1 { "" } else { "s" }).into();\n'
            'let label: SharedString = format!("Found {} {} across the codebase", '
            'file_count, if file_count == 1 { "conflict" } else { "conflicts" }).into();'
        )
        prepared, count = replace.normalize_source_strings(path, source)
        self.assertEqual(count, 2)
        self.assertEqual(prepared.count("}).into()"), 2)
        translated = self.translate(path, prepared)
        self.assertIn('"使用智能体解决合并冲突"', translated)
        self.assertIn('"在整个代码库中找到 {} 个冲突"', translated)
        self.assertNotIn('"conflicts"', translated)
        self.assertEqual(self.translate(path, translated), translated)
        unchanged, count = replace.normalize_source_strings("zed/crates/other.rs", source)
        self.assertEqual((unchanged, count), (source, 0))

    def test_runtime_identifiers_and_remote_output_markers_remain_english(self):
        samples = {
            "terminal_view/src/terminal_view.rs": 'dispatch_context.add("Terminal"); "Terminal"',
            "git_ui/src/git_picker.rs": 'key_context.add("Pane");',
            "settings_ui/src/pages/skill_creator.rs": 'builder.header("Authorization", token)',
            "project_panel/src/project_panel.rs": 'message.contains("File is too large to load")',
            "settings_ui/src/pages/mcp_servers_page.rs": 'name.strip_suffix(" MCP Server").or_else(|| name.strip_suffix(" Context Server"))',
            "settings_ui/src/pages/tool_permissions_setup.rs": 'reason.contains("built-in security rule")',
        }
        for relative, source in samples.items():
            with self.subTest(path=relative):
                self.assertEqual(self.translate("zed/crates/" + relative, source), source)
        source = r'"Create pull request"; "View merge request"; "Everything up-to-date\n"'
        self.assertEqual(self.translate("zed/crates/git_ui/src/remote_output.rs", source), source)

    def test_secondary_ui_labels_and_formatted_counts(self):
        samples = {
            "title_bar/src/title_bar.rs": (
                'Tooltip::with_meta("Branch & Stash", action, "Currently Checked Out: {}", cx)',
                ['"分支与贮藏"', '"当前检出：{}"'],
            ),
            "settings_ui/src/pages/tool_permissions_setup.rs": (
                'format!("{} rules", count); format!("Denied: {}", reason)',
                ['"{} 条规则"', '"已拒绝：{}"'],
            ),
            "workspace/src/security_modal.rs": (
                'Button::new("trust", "Trust and Continue"); .label("Trust all projects in")',
                ['"信任并继续"', '"信任此位置中的所有项目"'],
            ),
        }
        for relative, (source, expected_labels) in samples.items():
            with self.subTest(path=relative):
                translated = self.translate("zed/crates/" + relative, source)
                for label in expected_labels:
                    self.assertIn(label, translated)

    def test_debugger_panel_empty_state_and_controls(self):
        panel_path = "zed/crates/debugger_ui/src/debugger_panel.rs"
        panel_source = (
            'Some("Debug Panel"); "Breakpoints"; "No Breakpoints Set"; '
            '"New Session"; "Edit debug.json"; "Debugger Docs"; "Debugger Extensions"; '
            '"Start Debug Session"; "Open Debug Adapter Logs"; "Step Back in Session History"'
        )
        translated_panel = self.translate(panel_path, panel_source)
        for expected in [
            '"调试面板"',
            '"断点"',
            '"尚未设置断点"',
            '"新建会话"',
            '"编辑 debug.json"',
            '"调试器文档"',
            '"调试器扩展"',
            '"开始调试会话"',
            '"打开调试适配器日志"',
            '"回退到上一个会话历史状态"',
        ]:
            self.assertIn(expected, translated_panel)

        persistence_path = "zed/crates/debugger_ui/src/persistence.rs"
        pane_source = '"Breakpoints"; "Memory View"; "Lists all active breakpoints set in the code"'
        translated_panes = self.translate(persistence_path, pane_source)
        self.assertIn('"断点"', translated_panes)
        self.assertIn('"内存视图"', translated_panes)
        self.assertIn('"列出代码中设置的所有活动断点"', translated_panes)

    def test_editor_controls_menu_missing_entries(self):
        path = "zed/crates/zed/src/zed/quick_action_bar.rs"
        source = (
            '"Inline Values"; "Semantic Highlights"; "Code Lens"; "Minimap"; '
            '"Diff Against Default Branch"; "Helix Mode"; '
            '"Inline diagnostics are not available until regular diagnostics are enabled."'
        )
        translated = self.translate(path, source)
        for expected in [
            '"内联值"',
            '"语义高亮"',
            '"代码透镜"',
            '"小地图"',
            '"与默认分支比较"',
            '"Helix 模式"',
            '"启用常规诊断后才能使用内联诊断。"',
        ]:
            self.assertIn(expected, translated)

    def test_dry_run_does_not_write_and_repeated_apply_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_path = root / "crates/git_ui/src/git_ui.rs"
            source_path.parent.mkdir(parents=True)
            source_path.write_bytes(b'.action("Fetch From", action)\r\n')
            dictionary = root / "translations.json"
            dictionary.write_text(
                json.dumps({"zed/crates/git_ui/src/git_ui.rs": {"Fetch From": "从指定远程获取"}}),
                encoding="utf-8",
            )
            original = source_path.read_bytes()
            arguments = ["replace.py", str(dictionary), "--zed-dir", str(root)]
            with contextlib.redirect_stdout(io.StringIO()):
                with patch("sys.argv", arguments + ["--dry-run"]):
                    self.assertEqual(replace.main(), 0)
                self.assertEqual(source_path.read_bytes(), original)
                with patch("sys.argv", arguments):
                    self.assertEqual(replace.main(), 0)
                translated = source_path.read_bytes()
                with patch("sys.argv", arguments):
                    self.assertEqual(replace.main(), 0)
            self.assertEqual(source_path.read_bytes(), translated)
            self.assertIn(b"\r\n", translated)

    def test_new_ui_sources_are_in_extraction_scope(self):
        paths = [extract.relative_source_path(path).as_posix() for path in extract.input_file_paths]
        self.assertEqual(len(paths), len(set(paths)))
        for path in [
            "crates/git_ui/src/commit_modal.rs",
            "crates/git_ui/src/commit_context_menu.rs",
            "crates/git_ui/src/stash_picker.rs",
            "crates/git_ui/src/git_panel/branch_mode.rs",
            "crates/debugger_ui/src/debugger_panel.rs",
            "crates/debugger_ui/src/persistence.rs",
            "crates/zed/src/zed/quick_action_bar.rs",
            "crates/outline_panel/src/outline_panel.rs",
            "crates/workspace/src/dock.rs",
            "crates/settings_ui/src/pages/mcp_servers_page.rs",
        ]:
            with self.subTest(path=path):
                self.assertIn(path, paths)


if __name__ == "__main__":
    unittest.main()
