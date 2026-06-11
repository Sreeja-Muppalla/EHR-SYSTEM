DELIMITER $$
CREATE TRIGGER trg_patient_insert
AFTER INSERT ON Patient
FOR EACH ROW
BEGIN
    INSERT INTO Audit_Log
    (User_ID, Action_Performed, Affected_Table)
    VALUES
    (1, CONCAT('New patient registered (ID ', NEW.Patient_ID, ')'), 'Patient');
END $$

DELIMITER $$
CREATE TRIGGER trg_patient_update
AFTER UPDATE ON Patient
FOR EACH ROW
BEGIN
    INSERT INTO Audit_Log
    (User_ID, Action_Performed, Affected_Table)
    VALUES
    (1, CONCAT('Patient ID ', NEW.Patient_ID, ' updated'), 'Patient');
END $$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trg_appointment_insert
AFTER INSERT ON Appointment
FOR EACH ROW
BEGIN
    INSERT INTO Audit_Log
    (User_ID, Action_Performed, Affected_Table)
    VALUES
    (1, CONCAT('New appointment scheduled (ID ', NEW.Appointment_ID, ')'), 'Appointment');
END $$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trg_appointment_update
AFTER UPDATE ON Appointment
FOR EACH ROW
BEGIN
    INSERT INTO Audit_Log
    (User_ID, Action_Performed, Affected_Table)
    VALUES
    (1, CONCAT('Appointment ID ', NEW.Appointment_ID, ' updated'), 'Appointment');
END $$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trg_appointment_delete
AFTER DELETE ON Appointment
FOR EACH ROW
BEGIN
    INSERT INTO Audit_Log
    (User_ID, Action_Performed, Affected_Table)
    VALUES
    (1, CONCAT('Appointment ID ', OLD.Appointment_ID, ' deleted'), 'Appointment');
END $$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trg_labtest_insert
AFTER INSERT ON Lab_Test
FOR EACH ROW
BEGIN
    INSERT INTO Audit_Log
    (User_ID, Action_Performed, Affected_Table)
    VALUES
    (1, CONCAT('New lab test requested (ID ', NEW.Test_ID, ')'), 'Lab_Test');
END $$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trg_labtest_update
AFTER UPDATE ON Lab_Test
FOR EACH ROW
BEGIN
    INSERT INTO Audit_Log
    (User_ID, Action_Performed, Affected_Table)
    VALUES
    (1, CONCAT('Lab Test ID ', NEW.Test_ID, ' updated'), 'Lab_Test');
END $$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trg_labreport_insert
AFTER INSERT ON Lab_Report
FOR EACH ROW
BEGIN
    INSERT INTO Audit_Log
    (User_ID, Action_Performed, Affected_Table)
    VALUES
    (1, CONCAT('New lab report generated (ID ', NEW.Report_ID, ')'), 'Lab_Report');
END $$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trg_labreport_update
AFTER UPDATE ON Lab_Report
FOR EACH ROW
BEGIN
    INSERT INTO Audit_Log
    (User_ID, Action_Performed, Affected_Table)
    VALUES
    (1, CONCAT('Lab Report ID ', NEW.Report_ID, ' updated'), 'Lab_Report');
END $$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trg_prescription_insert
AFTER INSERT ON Prescription
FOR EACH ROW
BEGIN
    INSERT INTO Audit_Log
    (User_ID, Action_Performed, Affected_Table)
    VALUES
    (1, CONCAT('New prescription created (ID ', NEW.Prescription_ID, ')'), 'Prescription');
END $$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trg_prescription_update
AFTER UPDATE ON Prescription
FOR EACH ROW
BEGIN
    INSERT INTO Audit_Log
    (User_ID, Action_Performed, Affected_Table)
    VALUES
    (1, CONCAT('Prescription ID ', NEW.Prescription_ID, ' updated'), 'Prescription');
END $$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trg_billing_insert
AFTER INSERT ON Billing
FOR EACH ROW
BEGIN
    INSERT INTO Audit_Log
    (User_ID, Action_Performed, Affected_Table)
    VALUES
    (1, CONCAT('New billing record created (ID ', NEW.Bill_ID, ')'), 'Billing');
END $$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trg_billing_update
AFTER UPDATE ON Billing
FOR EACH ROW
BEGIN
    INSERT INTO Audit_Log
    (User_ID, Action_Performed, Affected_Table)
    VALUES
    (1, CONCAT('Billing ID ', NEW.Bill_ID, ' payment status updated'), 'Billing');
END $$
DELIMITER ;