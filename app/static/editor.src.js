import { indentWithTab } from "@codemirror/commands";
import { python } from "@codemirror/lang-python";
import { sql, SQLite } from "@codemirror/lang-sql";
import { indentUnit } from "@codemirror/language";
import { EditorState } from "@codemirror/state";
import { oneDark } from "@codemirror/theme-one-dark";
import { keymap } from "@codemirror/view";
import { EditorView, basicSetup } from "codemirror";

window.codeEditor = (parent, doc, change, dark, isSQL = false) =>
  new EditorView({
    doc,
    parent,
    extensions: [
      basicSetup,
      indentUnit.of("    "),
      EditorState.tabSize.of(4),
      keymap.of([indentWithTab]),
      isSQL ? sql({ dialect: SQLite }) : python(),
      EditorView.lineWrapping,
      ...(dark ? [oneDark] : []),
      EditorView.updateListener.of((v) => {
        if (v.docChanged) change(v.state.doc.toString());
      }),
    ],
  });
