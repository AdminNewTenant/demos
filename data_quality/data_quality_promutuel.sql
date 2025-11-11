-- SELECT Table
SELECT * FROM [SalesLT].[Customer];

-- DROP CONSTRAINT Table
ALTER TABLE [SalesLT].[Customer] ALTER COLUMN [FirstName] NVARCHAR(50) NULL;
ALTER TABLE [SalesLT].[Customer] ALTER COLUMN [MiddleName] NVARCHAR(50) NULL;
ALTER TABLE [SalesLT].[Customer] ALTER COLUMN [LastName] NVARCHAR(50) NULL;
ALTER TABLE [SalesLT].[Customer] ALTER COLUMN [NameStyle] BIT NOT NULL;
ALTER TABLE [SalesLT].[Customer] ALTER COLUMN [Phone] NVARCHAR(50) NULL;
ALTER TABLE [SalesLT].[CustomerAddress] ALTER COLUMN [AddressType] NVARCHAR(50) NULL;

ALTER TABLE [SalesLT].[Address] ALTER COLUMN [StateProvince] NVARCHAR(50) NULL;
ALTER TABLE [SalesLT].[Address] ALTER COLUMN [CountryRegion] NVARCHAR(50) NULL;

-- Critical Data Element
EXEC sp_rename 'SalesLT.CustomerAddress.CustomerID', 'CustomerIdentifier', 'COLUMN';

-- DROP Constraint [SalesLT].[CustomerAddress]
ALTER TABLE [SalesLT].[CustomerAddress] DROP CONSTRAINT PK_CustomerAddress_CustomerID_AddressID;
ALTER TABLE [SalesLT].[CustomerAddress] DROP CONSTRAINT FK_CustomerAddress_Address_AddressID;
ALTER TABLE [SalesLT].[CustomerAddress] DROP CONSTRAINT FK_CustomerAddress_Customer_CustomerID;

-- DROP Constraint [SalesLT].[Address]
ALTER TABLE [SalesLT].[SalesOrderHeader] DROP CONSTRAINT FK_SalesOrderHeader_Address_BillTo_AddressID;
ALTER TABLE [SalesLT].[SalesOrderHeader] DROP CONSTRAINT FK_SalesOrderHeader_Address_ShipTo_AddressID;
ALTER TABLE [SalesLT].[SalesOrderHeader] DROP CONSTRAINT FK_SalesOrderHeader_Customer_CustomerID;
ALTER TABLE [SalesLT].[Address] DROP CONSTRAINT PK_Address_AddressID;

-- DROP Constraint [SalesLT].[Customer]
ALTER TABLE [SalesLT].[Customer] DROP CONSTRAINT PK_Customer_CustomerID;

SELECT * FROM [SalesLT].[CustomerAddress];
SELECT * FROM [SalesLT].[Address];

-- Table Lookup - Data Quality Rules
DROP TABLE [SalesLT].[ReferenceAddress];
CREATE TABLE [SalesLT].[ReferenceAddress] (
	City NVARCHAR(50) NULL,
	StateProvince NVARCHAR(50) NULL,
	CountryRegion NVARCHAR(15) NULL
)

INSERT INTO [SalesLT].[ReferenceAddress] (City, StateProvince, CountryRegion)
SELECT 
	[City],
	[StateProvince],
	[CountryRegion]
	FROM [SalesLT].[Address]
	GROUP BY [City], [StateProvince], [CountryRegion];

SELECT * FROM [SalesLT].[ReferenceAddress];

-- Examples:
-- Orlando Gee
-- Janet Gates
SELECT * FROM [SalesLT].[Customer];

-- Data Quality Problems for [SalesLT].[Customer]

-- CASE 1: Duplicate Rows FirstName, LastName, EmailAddress
UPDATE [SalesLT].[Customer]
SET
[FirstName] = 'Orlando',
[LastName] = 'Gee'
[EmailAddress] = 'orlando0@adventure-works.com'
WHERE [CustomerID] = 2

UPDATE [SalesLT].[Customer]
SET
[FirstName] = 'Janet',
[LastName] = 'Gates'
[EmailAddress] = 'janet1@adventure-works.com'
WHERE [CustomerID] = 3

-- CASE 2: Blank Fields FirstName, LastName
UPDATE [SalesLT].[Customer]
SET
[FirstName] = NULL,
[LastName] = NULL
WHERE [CustomerID] IN ('43', '46', '47', '52', '55');

-- CASE 3: EmailAddress
UPDATE [SalesLT].[Customer]
SET
[EmailAddress] = 'donna4848outlook.com'
WHERE [CustomerID] IN ('147', '148', '149');

-- Data Quality Problems for [SalesLT].[Address]

-- CASE 1: EmailAddress
SELECT * FROM [SalesLT].[Address]

UPDATE [SalesLT].[Address]
SET
[AddressLine2] = [AddressLine1]
WHERE [AddressID] IN ('297', '445', '447', '448', '449');

-- Data Quality Problems for [SalesLT].[Address]
SELECT * FROM [SalesLT].[ReferenceAddress];

-- CASE 2: Table Lookup for Cities
DELETE FROM [SalesLT].[ReferenceAddress]
WHERE [City] IN ('Austin', 'Arlington', 'Baldwin Park');

