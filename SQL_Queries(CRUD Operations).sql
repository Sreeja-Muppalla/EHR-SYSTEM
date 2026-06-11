INSERT INTO Patient VALUES
(51,'Test Patient','M','2000-01-01','A+','9999999999','Test Address','2026-05-01');

UPDATE Patient
SET Phone_Number = '8888888888'
WHERE Patient_ID = 51;

DELETE FROM Patient
WHERE Patient_ID = 51;

UPDATE Appointment
SET Appointment_Status = 'Completed'
WHERE Appointment_ID = 4;

UPDATE Billing
SET Payment_Status = 'Paid'
WHERE Bill_ID = 12;

SELECT p.Full_Name, d.Full_Name, a.Appointment_Date, a.Appointment_Status
FROM Appointment a
JOIN Patient p ON a.Patient_ID = p.Patient_ID
JOIN Doctor d ON a.Doctor_ID = d.Doctor_ID;

SELECT p.Full_Name, dg.Diagnosis_Name, dg.Diagnosis_Date
FROM Diagnosis dg
JOIN Patient p ON dg.Patient_ID = p.Patient_ID;

SELECT pr.Medication_Name, p.Full_Name, d.Full_Name
FROM Prescription pr
JOIN Patient p ON pr.Patient_ID = p.Patient_ID
JOIN Doctor d ON pr.Doctor_ID = d.Doctor_ID;

SELECT lt.Test_Name, lr.Result_Summary
FROM Lab_Test lt
JOIN Lab_Report lr ON lt.Test_ID = lr.Test_ID;

SELECT n.Full_Name, d.Department_Name, n.Shift_Timing
FROM Nurse n
JOIN Department d ON n.Department_ID = d.Department_ID;

SELECT COUNT(*) AS Total_Patients FROM Patient;

SELECT AVG(Total_Amount) AS Avg_Bill FROM Billing;

SELECT SUM(Total_Amount) AS Total_Revenue FROM Billing
WHERE Payment_Status = 'Paid';

SELECT Doctor_ID, COUNT(*) AS Total_Appointments
FROM Appointment
GROUP BY Doctor_ID;

SELECT Diagnosis_Name, COUNT(*) AS Count
FROM Diagnosis
GROUP BY Diagnosis_Name
ORDER BY Count DESC;

SELECT * FROM Patient
WHERE Date_of_Birth > '2000-01-01';

SELECT * FROM Vital_Signs
WHERE Temperature > 100;

SELECT * FROM Billing
WHERE Total_Amount BETWEEN 1000 AND 3000;

SELECT * FROM Department
WHERE Department_Name IN ('Cardiology','Neurology','Pediatrics');

SELECT * FROM Appointment
WHERE Appointment_Status = 'Completed';

SELECT Patient_ID, Total_Amount
FROM Billing
WHERE Total_Amount > (SELECT AVG(Total_Amount) FROM Billing);

SELECT Doctor_ID
FROM Appointment
GROUP BY Doctor_ID
HAVING COUNT(*) = (
    SELECT MAX(cnt) FROM (
        SELECT COUNT(*) AS cnt
        FROM Appointment
        GROUP BY Doctor_ID
    ) AS temp
);

SELECT Full_Name
FROM Patient
WHERE Patient_ID IN (
    SELECT Patient_ID FROM Diagnosis
    WHERE Diagnosis_Name = 'Pneumonia'
);

SELECT Patient_ID
FROM Patient
WHERE Patient_ID NOT IN (
    SELECT Patient_ID FROM Appointment
    WHERE Appointment_Status = 'No-show'
);

SELECT Doctor_ID
FROM Prescription
GROUP BY Doctor_ID
HAVING COUNT(*) > 2;

SELECT Diagnosis_Name, COUNT(*) AS Frequency
FROM Diagnosis
GROUP BY Diagnosis_Name
ORDER BY Frequency DESC;

SELECT Doctor_ID, COUNT(*) AS Patients_Treated
FROM Diagnosis
GROUP BY Doctor_ID
ORDER BY Patients_Treated DESC;

SELECT MONTH(Billing_Date) AS Month, SUM(Total_Amount) AS Revenue
FROM Billing
GROUP BY MONTH(Billing_Date);

SELECT Patient_ID, Temperature, Blood_Pressure
FROM Vital_Signs
WHERE Temperature > 100 OR Blood_Pressure > '140/90';

SELECT Test_Status, COUNT(*) AS Count
FROM Lab_Test
GROUP BY Test_Status;

