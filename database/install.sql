DELETE FROM api_process_log WHERE event_handler_id IN (SELECT id FROM api_event_handler WHERE solution_id=10007);
DELETE FROM api_group_permission WHERE solution_id=10007;
DELETE FROM api_user_group WHERE solution_id=10007;
DELETE FROM api_session WHERE user_id IN(100070001);
DELETE FROM api_user WHERE solution_id=10007;
DELETE FROM api_group WHERE solution_id=10007;
DELETE FROM api_event_handler WHERE solution_id=10007;
DELETE FROM api_table_view where solution_id=10007;
DELETE FROM api_ui_app_nav_item WHERE solution_id=10007;

CREATE TABLE IF NOT EXISTS trash_appointment_type(
    id varchar(50) NOT NULL,
    name varchar(50) NOT NULL,
    created_on timestamp default CURRENT_TIMESTAMP NOT NULL,
    PRIMARY KEY(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS trash_appointment(
    id int NOT NULL,
    color varchar(25) NULL,
    day datetime NOT NULL,
    description varchar(50) NULL,
    title varchar(50) NOT NULL,
    type_id varchar(50),
    created_on timestamp default CURRENT_TIMESTAMP NOT NULL,
    PRIMARY KEY(id),
    FOREIGN KEY(type_id) REFERENCES trash_appointment_type(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT IGNORE trash_appointment_type (id, name) VALUES ('SZ_P','Altpapier (120l, 240l)');
INSERT IGNORE trash_appointment_type (id, name) VALUES ('SZ_BIO','Bioagfall');
INSERT IGNORE trash_appointment_type (id, name) VALUES ('SZ_R','Restabfall (bis 240l)');
INSERT IGNORE trash_appointment_type (id, name) VALUES ('SRB_GT','Gelbe Tonne');



/*
Meta Data
*/
INSERT IGNORE INTO api_solution(id,name) VALUES (10007, 'Entsorgungskalender');
INSERT IGNORE INTO api_user (id,username,password,is_admin,disabled,solution_id) VALUES (100070001,'Entsorgung','password',0,0,10007);
INSERT IGNORE INTO api_group(id,groupname,solution_id) VALUES (100070001,'Entsorgung',10007);
INSERT IGNORE INTO api_user_group(user_id,group_id,solution_id) VALUES (100070001,100070001,10007);

INSERT IGNORE INTO api_table(id,alias,table_name,id_field_name,id_field_type,desc_field_name,enable_audit_log,solution_id)
    VALUES
    (100070001,'trash_appointment_type','trash_appointment_type','id','string','name',-1,10007);

INSERT IGNORE INTO api_table(id,alias,table_name,id_field_name,id_field_type,desc_field_name,enable_audit_log,solution_id)
    VALUES
    (100070002,'trash_appointment','trash_appointment','id','string','title',-1,10007);


/* older versions created the fields of trash_appointment for trash_appointment_type */
DELETE FROM api_table_field WHERE table_id=100070001 AND name IN ('color','day','description','title','trash_id');

call api_proc_create_table_field_instance(100070001,10, 'id','ID', 'string',1,'{"disabled": true}', @out_value);

call api_proc_create_table_field_instance(100070002,10, 'id','ID', 'int',14,'{"disabled": true}', @out_value);
call api_proc_create_table_field_instance(100070002,20, 'color','Farbe','string',1,'{"disabled": true}', @out_value);
call api_proc_create_table_field_instance(100070002,30, 'day','Tag','datetime',9,'{"disabled": true}', @out_value);
call api_proc_create_table_field_instance(100070002,40, 'description','Beschreibung','string',1,'{"disabled": true}', @out_value);
call api_proc_create_table_field_instance(100070002,50, 'title','Titel','string',1,'{"disabled": true}', @out_value);
call api_proc_create_table_field_instance(100070002,60, 'type_id','Type','lookup',2,'{"disabled": true}', @out_value);

INSERT IGNORE INTO api_group_permission (group_id,table_id,mode_create,mode_read,mode_update,mode_delete,solution_id)
    VALUES
    (100070001,100070001,-1,-1,-1,-1,10007);

INSERT IGNORE INTO api_group_permission (group_id,table_id,mode_create,mode_read,mode_update,mode_delete,solution_id)
    VALUES
    (100070001,100070002,-1,-1,-1,-1,10007);



INSERT IGNORE INTO api_table_view (id,type_id,name,table_id,id_field_name,solution_id,columns,fetch_xml) VALUES (
100070001,'LISTVIEW','default',100070002,'id',10007,'{"id": {}, "title": {}, "day": {}, "type_id": {}}','<restapi type="select">
    <table name="trash_appointment" alias="i"/>
    <filter type="or">
        <condition field="title" alias="i" value="$$query$$" operator="$$operator$$"/>
    </filter>
    <orderby>
        <field name="id" alias="i" sort="DESC"/>
    </orderby>
    <select>
        <field name="id" table_alias="i" header="ID"/>
        <field name="title" table_alias="i" header="Titel"/>
        <field name="day" table_alias="i" header="Tag"/>
        <field name="type_id" table_alias="i" header="Tonne"/>
    </select>
</restapi>');

INSERT IGNORE INTO api_table_view (id,type_id,name,table_id,id_field_name,solution_id,columns,fetch_xml) VALUES (
100070002,'LISTVIEW','default',100070001,'id',10007,'{"id": {}, "name": {}}','<restapi type="select">
    <table name="trash_appointment_type" alias="i"/>
    <filter type="or">
        <condition field="id" alias="i" value="$$query$$" operator="$$operator$$"/>
        <condition field="name" alias="i" value="$$query$$" operator="$$operator$$"/>
    </filter>
    <orderby>
        <field name="name" alias="i" sort="ASC"/>
    </orderby>
    <select>
        <field name="id" table_alias="i" header="ID"/>
        <field name="name" table_alias="i" header="Name"/>
    </select>
</restapi>');

/* Main menu */
INSERT IGNORE INTO api_ui_app (id,name,description,home_url,solution_id)
    VALUES (100070001,'Entsorgung','Abfuhrtermine','/ui/v1.0/data/view/trash_appointment/default?app_id=100070001',10007);

INSERT IGNORE INTO api_ui_app_nav_item(id,app_id,name,url,type_id,solution_id)
    VALUES (100070001,100070001,'Termine','/ui/v1.0/data/view/trash_appointment/default',1,10007);
INSERT IGNORE INTO api_ui_app_nav_item(id,app_id,name,url,type_id,solution_id)
    VALUES (100070002,100070001,'Typen','/ui/v1.0/data/view/trash_appointment_type/default',1,10007);

/* Tile for the smart home dashboard of IoTSensorNet (action iot_dashboard_get_widgets) */
INSERT IGNORE INTO api_event_handler (id,plugin_module_name,publisher,event,type,sorting,run_async,solution_id)
    VALUES (100070001,'trash_dashboard_widget','iot_dashboard_get_widgets','execute','before',100,0,10007);

/* The dashboard reads as IoTSrv (group 10000), only if IoTSensorNet is installed */
INSERT IGNORE INTO api_group_permission (group_id,table_id,mode_create,mode_read,mode_update,mode_delete,solution_id)
    SELECT id,100070002,0,-1,0,0,10007 FROM api_group WHERE id=10000 AND solution_id=10000;

/* Import of the collection dates from the online calendar (mymuell/jumomind), daily via schedule */
INSERT IGNORE INTO api_setting(setting,value,description,solution_id)
    VALUES ('trash.import.url','https://mymuell.jumomind.com/mmapp/api.php?r=dates&city_id=53967&area_id=826',
    'URL der Termine (mymuell/jumomind): https://mymuell.jumomind.com/mmapp/api.php?r=dates&city_id=<Ort>&area_id=<Straße>',10007);

INSERT IGNORE INTO api_event_handler (id,plugin_module_name,publisher,event,type,sorting,run_async,run_queue,solution_id)
    VALUES (100070002,'trash_import_appointments','trash_import_appointments','execute','before',100,-1,-1,10007);

/* without last_run_on the first import runs at the next minute after the installation, then daily */
INSERT IGNORE INTO api_schedule(id,name,cron,action,input,owner_id,is_enabled,solution_id)
    VALUES (100070001,'Entsorgung: Termine importieren','17 4 * * *','trash_import_appointments','{}',NULL,-1,10007);
