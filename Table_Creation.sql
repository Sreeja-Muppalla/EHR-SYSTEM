CREATE DATABASE Smart_EHR_System;
USE Smart_EHR_System;

CREATE TABLE Department (
	Department_ID INT PRIMARY KEY,
    Department_Name VARCHAR(100) UNIQUE,
    Department_Location VARCHAR(100)
);

CREATE TABLE User_Role (
	Role_ID INT PRIMARY KEY,
    Role_Name VARCHAR(50) UNIQUE,
    Role_Description VARCHAR(200)
);

CREATE TABLE Patient (
	Patient_ID INT PRIMARY KEY,
    Full_Name VARCHAR(100),
    Gender VARCHAR(10),
    Date_of_Birth DATE,
    Blood_Group VARCHAR(5),
    Phone_Number VARCHAR(15),
    Address VARCHAR(200),
    Registration_Date DATE 
);

CREATE TABLE Doctor (
	Doctor_ID INT PRIMARY KEY,
    Full_Name VARCHAR(100),
    Specialization VARCHAR(100),
    Phone_Number VARCHAR(15),
    Email VARCHAR(50) UNIQUE,
    Department_ID INT,
    
    FOREIGN KEY(Department_ID)
    References Department(Department_ID)
);

CREATE TABLE Nurse (
		Nurse_ID INT PRIMARY KEY,
        Full_Name VARCHAR(100),
        Phone_Number VARCHAR(15),
        Department_ID INT,
        Shift_Timing VARCHAR(50),
        
        FOREIGN KEY(Department_ID)
        References Department(Department_ID)
);

CREATE TABLE User_Account (
	User_ID INT PRIMARY KEY,
    Username VARCHAR(50) UNIQUE,
    Password_Hash VARCHAR(255),
    Role_ID INT,
    Account_Status VARCHAR(50),
    
    FOREIGN KEY(Role_ID)
    REFERENCES User_Role(Role_ID)
);

CREATE TABLE Appointment (
	Appointment_ID INT PRIMARY KEY,
	Patient_ID INT,
	Doctor_ID INT,
	Appointment_Date DATE,
	Appointment_Time TIME,
	Appointment_Status VARCHAR(50),
	
    FOREIGN KEY(Patient_ID)
    REFERENCES Patient(Patient_ID),
    
    FOREIGN KEY(Doctor_ID)
    REFERENCES Doctor(Doctor_ID)
);

CREATE TABLE Diagnosis (
	Diagnosis_ID INT PRIMARY KEY,
    Patient_ID INT,
    Doctor_ID INT,
    Diagnosis_Name VARCHAR(100),
    Symptoms VARCHAR(100),
    Diagnosis_Date DATE,
    Clinical_Notes VARCHAR(200),
    
    FOREIGN KEY(Patient_ID)
    REFERENCES Patient(Patient_ID),
    
    FOREIGN KEY(Doctor_ID)
    REFERENCES Doctor(Doctor_ID)
);

CREATE TABLE Prescription (
	Prescription_ID INT PRIMARY KEY,
    Diagnosis_ID INT,
    Patient_ID INT,
    Doctor_ID INT,
    Medication_Name VARCHAR(100), 
    Dosage VARCHAR(50),
    Frequency VARCHAR(50),
    Duration VARCHAR(50),
    
    FOREIGN KEY(Diagnosis_ID)
    REFERENCES Diagnosis(Diagnosis_ID),
	
    FOREIGN KEY(Patient_ID)
    REFERENCES Patient(Patient_ID),
    
    FOREIGN KEY(Doctor_ID)
    REFERENCES Doctor(Doctor_ID)
);

CREATE TABLE Vital_Signs(
	Vital_ID INT PRIMARY KEY,
    Patient_ID INT,
    Nurse_ID INT,
    Temperature DECIMAL(4,1),
    Blood_Pressure VARCHAR(50),
    Heart_Rate INT,
    Recorded_Date DATE,
    
    FOREIGN KEY (Patient_ID)
    REFERENCES Patient(Patient_ID),
    
    FOREIGN KEY (Nurse_ID)
    REFERENCES Nurse(Nurse_ID)
);

CREATE TABLE Lab_Test (
    Test_ID INT PRIMARY KEY,
    Patient_ID INT,
    Doctor_ID INT,
    Test_Name VARCHAR(100),
    Test_Date DATE,
    Test_Status VARCHAR(50),
    
    FOREIGN KEY (Patient_ID)
    REFERENCES Patient(Patient_ID),
    
    FOREIGN KEY (Doctor_ID)
    REFERENCES Doctor(Doctor_ID)
);

CREATE TABLE Lab_Report (
    Report_ID INT PRIMARY KEY,
    Test_ID INT UNIQUE,
    Technician_ID INT,
    Result_Summary VARCHAR(255),
    Report_Date DATE,
    Remarks VARCHAR(255),
    
    FOREIGN KEY (Test_ID)
    REFERENCES Lab_Test(Test_ID),
    
    FOREIGN KEY (Technician_ID)
    REFERENCES User_Account(User_ID)
);

CREATE TABLE Billing (
	Bill_ID INT PRIMARY KEY,
    Patient_ID INT,
    Billing_Date DATE,
    Total_Amount DECIMAL(10,2),
    Payment_Status VARCHAR(50),
    
    FOREIGN KEY(Patient_ID)
    REFERENCES Patient(Patient_ID)
);

CREATE TABLE Audit_Log (
	Log_ID INT PRIMARY KEY,
    User_ID INT,
    Action_Performed VARCHAR(200),
    Affected_Table VARCHAR(100),
    Action_Time DATETIME,
    
    FOREIGN KEY(User_ID)
    REFERENCES User_Account(User_ID)
);