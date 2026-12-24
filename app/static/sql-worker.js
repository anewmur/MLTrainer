"use strict";
importScripts("/static/sql-wasm.js");
onmessage = async ({ data: { query, fixtures } }) => {
  try {
    const SQL = await initSqlJs({ locateFile: () => "/static/sql-wasm.wasm" });
    const sets = [];
    for (const fixture of fixtures) {
      const bytes = Uint8Array.from(atob(fixture.data), (c) => c.charCodeAt(0));
      const db =
        fixture.format === "sql" ? new SQL.Database() : new SQL.Database(bytes);
      if (fixture.format === "sql") db.run(new TextDecoder().decode(bytes));
      db.run("PRAGMA trusted_schema=OFF");
      if (fixture.allow_dml) db.run(query);
      db.run("PRAGMA query_only=ON");
      if (query === null) {
        const schema = db.exec("SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name LIMIT 40")[0];
        for (const [name, ddl] of schema?.values || []) {
          const stmt = db.prepare('SELECT * FROM "' + name.replaceAll('"','""') + '" LIMIT 100');
          const rows = [];
          while (stmt.step()) rows.push(stmt.get().map(v => v instanceof Uint8Array ? "[BLOB]" : v));
          sets.push({name, ddl, columns: stmt.getColumnNames(), rows});
          stmt.free();
        }
        db.close();
        continue;
      }
      const stmt = db.prepare(fixture.allow_dml ? fixture.inspect : query);
      const rows = [];
      while (stmt.step()) {
        if (rows.length >= 2000) throw Error("Максимум 2000 строк результата.");
        const values = stmt.get();
        if (values.some((v) => v instanceof Uint8Array))
          throw Error("Преобразуй двоичные данные в текст.");
        rows.push(values);
      }
      const columns = stmt.getColumnNames();
      if (!columns.length) throw Error("Ожидается SELECT с набором столбцов.");
      sets.push({ columns, rows });
      stmt.free();
      db.close();
    }
    postMessage({ sets });
  } catch (err) {
    postMessage({ error: (err?.message || String(err)) });
  }
};
