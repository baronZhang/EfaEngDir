QUERY_TABLES_COLUMNS = """
-- Tables & Columns
SELECT s.name AS SchemaName, t.name AS TableName, c.name AS ColumnName, 
       ty.name AS DataType, c.max_length, c.precision, c.scale, c.is_nullable,
       c.is_identity, dc.definition AS DefaultValue
FROM sys.tables t
INNER JOIN sys.schemas s ON t.schema_id = s.schema_id
INNER JOIN sys.columns c ON t.object_id = c.object_id
INNER JOIN sys.types ty ON c.user_type_id = ty.user_type_id
LEFT JOIN sys.default_constraints dc ON c.default_object_id = dc.object_id
WHERE s.name = 'dbo' AND t.is_ms_shipped = 0
ORDER BY t.name, c.column_id;
"""

QUERY_INDEXES = """
-- Indexes
SELECT s.name AS SchemaName, t.name AS TableName, i.name AS IndexName,
       i.type_desc, i.is_unique, c.name AS ColumnName, ic.key_ordinal, ic.is_included_column
FROM sys.indexes i
INNER JOIN sys.tables t ON i.object_id = t.object_id
INNER JOIN sys.schemas s ON t.schema_id = s.schema_id
INNER JOIN sys.index_columns ic ON i.object_id = ic.object_id AND i.index_id = ic.index_id
INNER JOIN sys.columns c ON ic.object_id = c.object_id AND ic.column_id = c.column_id
WHERE i.is_primary_key = 0 AND i.type > 0 AND s.name = 'dbo' AND t.is_ms_shipped = 0
ORDER BY t.name, i.name, ic.key_ordinal;
"""

QUERY_VIEWS = """
-- Views
SELECT s.name AS SchemaName, v.name AS ViewName, 
       OBJECT_DEFINITION(v.object_id) AS Definition
FROM sys.views v
INNER JOIN sys.schemas s ON v.schema_id = s.schema_id
WHERE s.name = 'dbo';
"""

QUERY_PROCEDURES = """
-- Procedures
SELECT s.name AS SchemaName, p.name AS ProcedureName,
       OBJECT_DEFINITION(p.object_id) AS Definition
FROM sys.procedures p
INNER JOIN sys.schemas s ON p.schema_id = s.schema_id
WHERE s.name = 'dbo' AND p.is_ms_shipped = 0;
"""

QUERY_FUNCTIONS = """
-- Functions
SELECT s.name AS SchemaName, o.name AS FunctionName, o.type_desc,
       OBJECT_DEFINITION(o.object_id) AS Definition
FROM sys.objects o
INNER JOIN sys.schemas s ON o.schema_id = s.schema_id
WHERE o.type IN ('FN','IF','TF') AND s.name = 'dbo';
"""

QUERY_TRIGGERS = """
-- Triggers
SELECT s.name AS SchemaName, t.name AS TableName, tr.name AS TriggerName,
       tr.is_disabled, OBJECT_DEFINITION(tr.object_id) AS Definition
FROM sys.triggers tr
INNER JOIN sys.tables t ON tr.parent_id = t.object_id
INNER JOIN sys.schemas s ON t.schema_id = s.schema_id
WHERE s.name = 'dbo';
"""
