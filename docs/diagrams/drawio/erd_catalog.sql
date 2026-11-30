-- Dumps what the logical ERD needs from a database migrated to the latest version (see erd_notes.py):
-- columns, foreign keys, CHECK constraints and indexes of the public schema, as one JSON value.
select json_build_object(
 'columns', (select json_agg(json_build_object('t', c.table_name, 'n', c.column_name, 'nn', c.is_nullable = 'NO')
                            order by c.table_name, c.ordinal_position)
             from information_schema.columns c join information_schema.tables t
               on t.table_schema = c.table_schema and t.table_name = c.table_name
             where c.table_schema = 'public' and t.table_type = 'BASE TABLE'),
 'fks', (select json_agg(json_build_object('t', c.conrelid::regclass::text, 'rt', c.confrelid::regclass::text,
                         'c', (select json_agg(a.attname order by k.i) from unnest(c.conkey) with ordinality k(n, i)
                               join pg_attribute a on a.attrelid = c.conrelid and a.attnum = k.n)))
         from pg_constraint c join pg_namespace n on n.oid = c.connamespace
         where n.nspname = 'public' and c.contype = 'f'),
 'checks', (select json_agg(json_build_object('t', c.conrelid::regclass::text, 'name', c.conname,
                            'def', pg_get_constraintdef(c.oid)) order by c.conrelid::regclass::text, c.conname)
            from pg_constraint c join pg_namespace n on n.oid = c.connamespace
            where n.nspname = 'public' and c.contype = 'c'),
 'indexes', (select json_agg(json_build_object('t', i.indrelid::regclass::text, 'name', ci.relname,
                             'uniq', i.indisunique, 'pk', i.indisprimary, 'def', pg_get_indexdef(i.indexrelid))
                             order by i.indrelid::regclass::text, ci.relname)
             from pg_index i join pg_class ci on ci.oid = i.indexrelid
             join pg_namespace n on n.oid = ci.relnamespace
             where n.nspname = 'public'
));
