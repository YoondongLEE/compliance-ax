CREATE TABLE kc_certifications(id INTEGER PRIMARY KEY, cert TEXT, model TEXT, maker TEXT, category TEXT, name TEXT, status TEXT);
CREATE INDEX cert_key ON kc_certifications(cert);
CREATE TABLE product_recalls(id INTEGER PRIMARY KEY, cert TEXT, model TEXT, hazard TEXT);
CREATE INDEX recall_key ON product_recalls(cert);
CREATE INDEX recall_model ON product_recalls(model);
CREATE TABLE batches(id TEXT PRIMARY KEY);
CREATE TABLE product_requests(id INTEGER PRIMARY KEY,batch TEXT REFERENCES batches,sku TEXT,cert TEXT,model TEXT,maker TEXT,category TEXT,name TEXT);
CREATE INDEX request_batch ON product_requests(batch);
CREATE TABLE validation_rules(code TEXT PRIMARY KEY, severity TEXT, instruction TEXT);
CREATE TABLE validation_runs(id INTEGER PRIMARY KEY,batch TEXT UNIQUE REFERENCES batches,started TEXT DEFAULT CURRENT_TIMESTAMP,seconds REAL);
CREATE TABLE validation_results(id INTEGER PRIMARY KEY,run INTEGER REFERENCES validation_runs,request INTEGER UNIQUE REFERENCES product_requests,state TEXT);
CREATE TABLE validation_issues(result INTEGER REFERENCES validation_results,code TEXT REFERENCES validation_rules,PRIMARY KEY(result,code));
CREATE TABLE audit_logs(id INTEGER PRIMARY KEY,at TEXT DEFAULT CURRENT_TIMESTAMP,tool TEXT,success INTEGER,ms REAL,detail TEXT);

CREATE TABLE recall_tokens(recall_id INTEGER REFERENCES product_recalls,cert TEXT,PRIMARY KEY(cert,recall_id));
