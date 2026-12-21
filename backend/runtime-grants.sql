GRANT CONNECT ON DATABASE smartbooking TO sb_app;
GRANT USAGE ON SCHEMA public TO sb_app;
GRANT SELECT ON alembic_version,business,admin_user TO sb_app;
GRANT UPDATE (password_hash) ON admin_user TO sb_app;
GRANT SELECT,INSERT,DELETE ON admin_session TO sb_app;
GRANT SELECT,INSERT,UPDATE,DELETE ON rate_bucket TO sb_app;
GRANT SELECT,INSERT,UPDATE ON employee,service,customer,queue_counter,queue_ticket TO sb_app;
GRANT SELECT,INSERT,DELETE ON work_shift TO sb_app;
GRANT SELECT,INSERT,UPDATE,DELETE ON reservation TO sb_app;
GRANT SELECT,INSERT ON payment,audit_event TO sb_app;
GRANT USAGE ON SEQUENCE audit_event_id_seq TO sb_app;
GRANT UPDATE (name,address,phone,website,social_url,description_en,description_az,
    opening_hours,notify_bookings,notify_queue) ON business TO sb_app;
GRANT INSERT ON admin_user TO sb_app;
GRANT UPDATE (email,active) ON admin_user TO sb_app;
GRANT SELECT,INSERT,UPDATE,DELETE ON service_category,expense_category,expense TO sb_app;
GRANT SELECT,INSERT,DELETE ON employee_service TO sb_app;
GRANT SELECT,INSERT,UPDATE (status) ON notification_event TO sb_app;
GRANT SELECT,INSERT,UPDATE,DELETE ON employee_photo TO sb_app;
