
# Listen on Binance Websocket and write to mysql

## Set up mysql before running the code
1. Install mysql.  `brew install mysql `
 2.  Start msql.  `brew services start mysql`
 3. Connect to mysql.  `mysql -u root -p`
 4. Create the database with prefered name, here used 'binance'
 ```
 CREATE DATABASE binance CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
 CREATE USER 'appuser'@'localhost' IDENTIFIED BY 'strongpass';
 GRANT ALL ON binance.* TO 'appuser'@'localhost';
 FLUSH PRIVILEGES;
 ```
 5. Check on the database just created. 
 ```
 USE binance;
 SHOW TABLES;
```
 
