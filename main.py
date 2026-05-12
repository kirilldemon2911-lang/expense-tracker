import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
from datetime import datetime
from dateutil.parser import parse as parse_date

DATA_FILE = "data/expenses.json"
CATEGORIES = ["Еда", "Транспорт", "Развлечения", "Здоровье", "Одежда", "Другое"]

class ExpenseTracker:
    def __init__(self, root):
        self.root = root
        self.root.title("📊 Expense Tracker")
        self.root.geometry("900x600")
        self.expenses = []
        self.load_data()
        self.create_widgets()
        
    def create_widgets(self):
        # === Панель ввода ===
        input_frame = ttk.LabelFrame(self.root, text="➕ Добавить расход", padding=10)
        input_frame.pack(fill="x", padx=10, pady=5)
        
        # Сумма
        ttk.Label(input_frame, text="Сумма:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.amount_var = tk.StringVar()
        ttk.Entry(input_frame, textvariable=self.amount_var, width=15).grid(row=0, column=1, padx=5)
        
        # Категория
        ttk.Label(input_frame, text="Категория:").grid(row=0, column=2, padx=5, pady=5, sticky="e")
        self.category_var = tk.StringVar()
        category_combo = ttk.Combobox(input_frame, textvariable=self.category_var, 
                                       values=CATEGORIES, state="readonly", width=14)
        category_combo.grid(row=0, column=3, padx=5)
        category_combo.current(0)
        
        # Дата
        ttk.Label(input_frame, text="Дата (ДД.ММ.ГГГГ):").grid(row=0, column=4, padx=5, pady=5, sticky="e")
        self.date_var = tk.StringVar(value=datetime.now().strftime("%d.%m.%Y"))
        ttk.Entry(input_frame, textvariable=self.date_var, width=15).grid(row=0, column=5, padx=5)
        
        # Кнопка добавления
        ttk.Button(input_frame, text="Добавить", command=self.add_expense).grid(row=0, column=6, padx=10)
        
        # === Панель фильтрации ===
        filter_frame = ttk.LabelFrame(self.root, text="🔍 Фильтры", padding=10)
        filter_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(filter_frame, text="Категория:").grid(row=0, column=0, padx=5)
        self.filter_category = ttk.Combobox(filter_frame, values=["Все"] + CATEGORIES, 
                                            state="readonly", width=14)
        self.filter_category.grid(row=0, column=1, padx=5)
        self.filter_category.current(0)
        
        ttk.Label(filter_frame, text="С даты:").grid(row=0, column=2, padx=5)
        self.filter_date_from = tk.StringVar()
        ttk.Entry(filter_frame, textvariable=self.filter_date_from, width=12).grid(row=0, column=3, padx=5)
        
        ttk.Label(filter_frame, text="По дату:").grid(row=0, column=4, padx=5)
        self.filter_date_to = tk.StringVar()
        ttk.Entry(filter_frame, textvariable=self.filter_date_to, width=12).grid(row=0, column=5, padx=5)
        
        ttk.Button(filter_frame, text="Применить", command=self.apply_filters).grid(row=0, column=6, padx=10)
        ttk.Button(filter_frame, text="Сбросить", command=self.reset_filters).grid(row=0, column=7, padx=5)
        
        # === Панель статистики ===
        stats_frame = ttk.Frame(self.root)
        stats_frame.pack(fill="x", padx=10, pady=5)
        
        self.total_label = ttk.Label(stats_frame, text="💰 Всего: 0.00 ₽", 
                                     font=("Arial", 12, "bold"), foreground="green")
        self.total_label.pack(anchor="e")
        
        # === Таблица расходов ===
        table_frame = ttk.Frame(self.root)
        table_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        columns = ("date", "category", "amount")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)
        
        self.tree.heading("date", text="📅 Дата")
        self.tree.heading("category", text="📁 Категория")
        self.tree.heading("amount", text="💵 Сумма (₽)")
        
        self.tree.column("date", width=120, anchor="center")
        self.tree.column("category", width=150, anchor="center")
        self.tree.column("amount", width=100, anchor="e")
        
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Кнопки управления
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Button(btn_frame, text="🗑️ Удалить выбранное", command=self.delete_expense).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="💾 Сохранить", command=self.save_data).pack(side="right", padx=5)
        ttk.Button(btn_frame, text="📤 Экспорт JSON", command=self.export_json).pack(side="right", padx=5)
        
        self.refresh_table()
        
    def validate_input(self):
        """Проверка корректности ввода"""
        try:
            amount = float(self.amount_var.get().replace(',', '.'))
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Сумма должна быть положительным числом!")
            return None
            
        try:
            date_obj = parse_date(self.date_var.get(), dayfirst=True)
            date_str = date_obj.strftime("%d.%m.%Y")
        except:
            messagebox.showerror("Ошибка", "Неверный формат даты! Используйте ДД.ММ.ГГГГ")
            return None
            
        if not self.category_var.get():
            messagebox.showerror("Ошибка", "Выберите категорию!")
            return None
            
        return amount, date_str
        
    def add_expense(self):
        """Добавление новой записи"""
        result = self.validate_input()
        if not result:
            return
            
        amount, date_str = result
        category = self.category_var.get()
        
        expense = {
            "id": len(self.expenses) + 1,
            "date": date_str,
            "category": category,
            "amount": round(amount, 2)
        }
        
        self.expenses.append(expense)
        self.refresh_table()
        self.save_data()
        
        # Очистка полей
        self.amount_var.set("")
        self.date_var.set(datetime.now().strftime("%d.%m.%Y"))
        messagebox.showinfo("Успех", "Расход добавлен! ✅")
        
    def apply_filters(self):
        """Применение фильтров"""
        self.refresh_table()
        
    def reset_filters(self):
        """Сброс фильтров"""
        self.filter_category.current(0)
        self.filter_date_from.set("")
        self.filter_date_to.set("")
        self.refresh_table()
        
    def get_filtered_expenses(self):
        """Получение отфильтрованных расходов"""
        filtered = self.expenses.copy()
        
        # Фильтр по категории
        cat_filter = self.filter_category.get()
        if cat_filter != "Все":
            filtered = [e for e in filtered if e["category"] == cat_filter]
            
        # Фильтр по датам
        try:
            if self.filter_date_from.get():
                date_from = parse_date(self.filter_date_from.get(), dayfirst=True)
                filtered = [e for e in filtered 
                           if parse_date(e["date"], dayfirst=True) >= date_from]
            if self.filter_date_to.get():
                date_to = parse_date(self.filter_date_to.get(), dayfirst=True)
                filtered = [e for e in filtered 
                           if parse_date(e["date"], dayfirst=True) <= date_to]
        except Exception as ex:
            messagebox.showwarning("Внимание", f"Ошибка фильтрации дат: {ex}")
            
        return filtered
        
    def calculate_total(self, expenses):
        """Подсчёт суммы"""
        return sum(e["amount"] for e in expenses)
        
    def refresh_table(self):
        """Обновление таблицы"""
        # Очистка
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        # Получение данных
        expenses = self.get_filtered_expenses()
        
        # Заполнение таблицы
        for expense in sorted(expenses, key=lambda x: parse_date(x["date"], dayfirst=True), reverse=True):
            self.tree.insert("", "end", values=(
                expense["date"],
                expense["category"],
                f"{expense['amount']:.2f}"
            ))
            
        # Обновление статистики
        total = self.calculate_total(expenses)
        self.total_label.config(text=f"💰 Всего: {total:.2f} ₽")
        
    def delete_expense(self):
        """Удаление выбранной записи"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите запись для удаления!")
            return
            
        if messagebox.askyesno("Подтверждение", "Удалить выбранный расход?"):
            # Находим индекс удаляемого элемента
            item = self.tree.item(selected[0])["values"]
            for i, exp in enumerate(self.expenses):
                if (exp["date"] == item[0] and exp["category"] == item[1] 
                    and abs(exp["amount"] - float(item[2])) < 0.01):
                    del self.expenses[i]
                    break
            self.refresh_table()
            self.save_data()
            
    def save_data(self):
        """Сохранение в JSON"""
        os.makedirs("data", exist_ok=True)
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(self.expenses, f, ensure_ascii=False, indent=2)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить: {e}")
            
    def load_data(self):
        """Загрузка из JSON"""
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    self.expenses = json.load(f)
            except Exception as e:
                messagebox.showwarning("Внимание", f"Не удалось загрузить данные: {e}")
                self.expenses = []
                
    def export_json(self):
        """Экспорт данных"""
        from tkinter import filedialog
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")],
            title="Экспорт расходов"
        )
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(self.get_filtered_expenses(), f, ensure_ascii=False, indent=2)
                messagebox.showinfo("Успех", "Данные экспортированы! 📤")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось экспортировать: {e}")

def main():
    root = tk.Tk()
    # Установка стиля
    style = ttk.Style()
    style.theme_use("clam")
    
    app = ExpenseTracker(root)
    root.mainloop()

if __name__ == "__main__":
    main()