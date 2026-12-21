\set ON_ERROR_STOP on
CREATE ROLE sb_owner LOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOREPLICATION NOBYPASSRLS;
CREATE ROLE sb_app LOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOREPLICATION NOBYPASSRLS;
\password sb_owner
\password sb_app
CREATE DATABASE smartbooking OWNER sb_owner;
REVOKE ALL ON DATABASE smartbooking FROM PUBLIC;
\connect smartbooking
REVOKE ALL ON SCHEMA public FROM PUBLIC;
ALTER SCHEMA public OWNER TO sb_owner;
CREATE EXTENSION btree_gist WITH SCHEMA public;
ALTER ROLE sb_app IN DATABASE smartbooking SET statement_timeout='10s';
ALTER ROLE sb_app IN DATABASE smartbooking SET lock_timeout='5s';
ALTER ROLE sb_app IN DATABASE smartbooking SET idle_in_transaction_session_timeout='15s';
