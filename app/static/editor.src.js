import { sql, SQLite } from "@codemirror/lang-sql";
import { EditorView, basicSetup } from "codemirror";
import { python } from "@codemirror/lang-python";
import { oneDark } from "@codemirror/theme-one-dark";
window.codeEditor = (parent, doc, change, dark, isSQL = false) =>
  new EditorView({
    doc,
    parent,
    extensions: [
      basicSetup,
      isSQL ? sql({ dialect: SQLite }) : python(),
      EditorView.lineWrapping,
      ...(dark ? [oneDark] : []),
      EditorView.updateListener.of((v) => {
        if (v.docChanged) change(v.state.doc.toString());
      }),
    ],
  });
