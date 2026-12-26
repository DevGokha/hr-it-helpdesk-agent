CREATE EXTENSION vector;
CREATE TABLE employees (id text PRIMARY KEY, days integer CHECK(days>=0));
INSERT INTO employees VALUES ('E102',12),('E103',7);
CREATE TABLE policies (source text PRIMARY KEY, body text, embedding vector);
CREATE TABLE tickets (id serial PRIMARY KEY, category text, created timestamptz DEFAULT now());
