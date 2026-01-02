import java.util.Scanner; // get input

public class BankAccountProgram {

    public static void main(String[] args) {
        // Reads keyboard to tell program what to do
        Scanner input = new Scanner(System.in);

        /**
         * variables: store data and retrieve it later
         */
        // Variable to keep track of total money in all accounts
        double totalBalance = 0.0;

        // Variable to control whether to continue entering accounts
        char anotherAccount;

        // Repeat until user chooses not to enter another account
        do {
            // Get account information using methods (divide and conquer)
            String accountNumber = getAccountNumber(input);
            String accountType = getAccountType(input);
            String customerName = getCustomerName(input);
            double accountBalance = getAccountBalance(input);

            // Determine monthly fee based on account type
            double monthlyFee = determineMonthlyFee(accountType, accountBalance);

            // Display all account information
            displayAccountInfo(accountNumber, accountType, customerName, accountBalance, monthlyFee);

            // Add this account's balance to the running total
            totalBalance += accountBalance;

            // Ask if the user wants to enter another account
            System.out.print("\nDo you wish to enter information for another account? (Y/N): ");
            anotherAccount = input.next().charAt(0); // Get first character of user input
            input.nextLine(); // Clear input buffer to prevent skipping input
        } while (anotherAccount == 'Y' || anotherAccount == 'y'); // Continue if user says 'Y' or 'y'

        // Display total of all account balances
        System.out.printf("\nTotal amount of money deposited in all accounts: $%,.2f\n", totalBalance);

        // Close the scanner to free system resources
        input.close();
    }

    /**
     * Prompts the user to enter the account number.
     * Returns the account number as a String.
     */
    public static String getAccountNumber(Scanner input) {
        System.out.print("Please enter the Account Number: ");
        return input.nextLine(); // Read full line in case the account number includes spaces
    }

    /**
     * Displays account type options and validates the user's choice.
     * Returns "Checking" or "Savings" as a String.
     */
    public static String getAccountType(Scanner input) {
        int choice; // Variable for storing the user's menu choice

        // Loop until valid menu selection (1 or 2)
        do {
            System.out.println("\n1. Checking");
            System.out.println("2. Savings");
            System.out.print("Select an Account Type from the menu above: ");
            choice = input.nextInt(); // Read numeric choice
            input.nextLine(); // Clear input buffer

            // Validate choice
            if (choice != 1 && choice != 2) {
                System.out.println("Invalid selection. Please enter 1 or 2.");
            }
        } while (choice != 1 && choice != 2);

        // Return account type as text
        return (choice == 1) ? "Checking" : "Savings";
    }

    /**
     * Prompts the user for the customer's name and returns it.
     */
    public static String getCustomerName(Scanner input) {
        System.out.print("\nPlease enter the Customer's Name: ");
        return input.nextLine(); // Return name entered by user
    }

    /**
     * Prompts the user to enter the account balance.
     * Validates to ensure the balance is not negative.
     */
    public static double getAccountBalance(Scanner input) {
        double balance;

        // Repeat until the user enters a valid (non-negative) balance
        do {
            System.out.print("\nPlease enter the Account Balance: ");
            balance = input.nextDouble(); // Read numeric balance

            // Check for invalid input
            if (balance < 0) {
                System.out.println("Account balance cannot be negative. Please re-enter.");
            }
        } while (balance < 0);

        input.nextLine(); // Clear input buffer
        return balance;
    }

    /**
     * Determines and returns the monthly fee for the account.
     * - Savings accounts have no monthly fee.
     * - Checking accounts have a monthly fee = 0.1% of balance.
     */
    public static double determineMonthlyFee(String accountType, double balance) {
        if (accountType.equalsIgnoreCase("Checking")) {
            return balance * 0.001; // 0.1% fee for checking
        } else {
            return 0.0; // No fee for savings
        }
    }

    /**
     * Displays all account details (formatted for clarity).
     */
    public static void displayAccountInfo(String accountNumber, String accountType,
                                          String customerName, double balance, double monthlyFee) {
        System.out.println("\nAccount Number: " + accountNumber);
        System.out.println("Account Type: " + accountType);
        System.out.println("Customer Name: " + customerName);
        System.out.printf("Account Balance: $%,.2f\n", balance); // Format balance with commas and 2 decimals
        System.out.printf("Monthly Fee: $%,.2f\n", monthlyFee);   // Format fee with 2 decimals
    }
}
