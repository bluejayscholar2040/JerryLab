import sqlite3

from ticket_system import (
    initialize_database,
    create_ticket,
    list_tickets,
    search_tickets,
    update_ticket_status,
    generate_report
)


def main():
    initialize_database()

    while True:
        print("\n" + "=" * 45)
        print("JerryLab IT Support System v1.0")
        print("=" * 45)
        print("1. Create new ticket")
        print("2. View all tickets")
        print("3. Search tickets")
        print("4. Update ticket status")
        print("5. Generate analytics report")
        print("6. Exit application")

        try:
            choice = input("\nSelect an option: ").strip()

            if choice == "1":
                title = input("Ticket title: ")
                description = input("Description: ")
                priority = input(
                    "Priority (Low/Medium/High/Critical): "
                )
                create_ticket(title, description, priority)

            elif choice == "2":
                list_tickets()

            elif choice == "3":
                keyword = input("Search keyword: ")
                search_tickets(keyword)

            elif choice == "4":
                ticket_id = int(input("Ticket ID: "))
                status = input(
                    "Status (Open/In Progress/Resolved): "
                )
                update_ticket_status(ticket_id, status)

            elif choice == "5":
                generate_report()

            elif choice == "6":
                print("Thank you for using JerryLab.")
                break

            else:
                print("Invalid option. Please try again.")

        except (ValueError, sqlite3.Error) as error:
            print(f"Error: {error}")

        except (KeyboardInterrupt, EOFError):
            print("\nExiting JerryLab.")
            break


if __name__ == "__main__":
    main()
