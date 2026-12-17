(() => {
    const apiUrl = "/tasks/";
    const taskList = document.querySelector("#task-list");
    const emptyState = document.querySelector("#empty-state");
    const statusMessage = document.querySelector("#status-message");
    const createForm = document.querySelector("#new-task-form");
    const createCategoryForm = document.querySelector("#new-category-form");
    const categoryStatus = document.querySelector("#category-status");
    const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]").value;
    let tasks = [];
    let activeFilter = "all";

    document.querySelector("#today-label").textContent = new Intl.DateTimeFormat(undefined, {
        weekday: "short", month: "long", day: "numeric"
    }).format(new Date());

    async function request(url, options = {}) {
        const response = await fetch(url, {
            ...options,
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": csrfToken,
                ...options.headers
            }
        });
        if (!response.ok) {
            let detail = `Request failed (${response.status}).`;
            try {
                const body = await response.json();
                if (body.errors) {
                    detail = Object.values(body.errors).flat().map((error) => error.message).join(" ");
                } else if (body.error) {
                    detail = body.error;
                }
            } catch {
                // Keep the HTTP status message when the response has no JSON body.
            }
            throw new Error(detail);
        }
        return response.status === 204 ? null : response.json();
    }

    function showError(error) {
        statusMessage.textContent = error.message || "Something went wrong. Please try again.";
    }

    function makeElement(tag, className, text) {
        const element = document.createElement(tag);
        if (className) element.className = className;
        if (text !== undefined) element.textContent = text;
        return element;
    }

    function actionButton(label, symbol, className, onClick) {
        const button = makeElement("button", `action-button ${className}`, "");
        button.type = "button";
        button.setAttribute("aria-label", label);
        button.title = label;
        button.append(makeElement("span", "", symbol));
        button.append(makeElement("span", "action-label", label));
        button.addEventListener("click", onClick);
        return button;
    }

    function renderTask(task, index) {
        const card = makeElement("article", `task-card water-glass${task.completed ? " is-completed" : ""}`);
        card.style.animationDelay = `${Math.min(index * 45, 270)}ms`;
        card.dataset.taskId = task.id;

        const top = makeElement("div", "task-topline");
        const main = makeElement("div", "task-main");
        const checkbox = makeElement("input", "complete-toggle");
        checkbox.type = "checkbox";
        checkbox.checked = task.completed;
        checkbox.setAttribute("aria-label", `Mark "${task.title}" ${task.completed ? "incomplete" : "complete"}`);
        checkbox.addEventListener("change", async () => {
            checkbox.disabled = true;
            try {
                await request(`${apiUrl}${task.id}/`, {
                    method: "PATCH",
                    body: JSON.stringify({ completed: checkbox.checked })
                });
                task.completed = checkbox.checked;
                render();
            } catch (error) {
                checkbox.checked = task.completed;
                showError(error);
                checkbox.disabled = false;
            }
        });

        const titleBlock = makeElement("div", "");
        titleBlock.append(makeElement("h3", "task-title", task.title));
        if (task.description) titleBlock.append(makeElement("p", "task-description", task.description));
        main.append(checkbox, titleBlock);

        const actions = makeElement("div", "task-actions");
        actions.append(actionButton("Edit task", "✎", "edit-button", () => openEditor(card, task)));
        actions.append(actionButton("Delete task", "⌫", "delete-button", async (event) => {
            const button = event.currentTarget;
            button.disabled = true;
            try {
                await request(`${apiUrl}${task.id}/`, { method: "DELETE" });
                card.classList.add("is-removing");
                window.setTimeout(() => {
                    tasks = tasks.filter((item) => item.id !== task.id);
                    render();
                }, 220);
            } catch (error) {
                button.disabled = false;
                showError(error);
            }
        }));
        top.append(main, actions);
        card.append(top);

        const meta = makeElement("div", "task-meta");
        const priority = task.priority || "medium";
        meta.append(makeElement("span", `priority priority-${priority}`, `${priority[0].toUpperCase()}${priority.slice(1)} priority`));
        task.categories.forEach((category) => {
            meta.append(makeElement("span", "task-category", category.name));
        });
        if (task.due_date) {
            const overdue = !task.completed && task.due_date < new Date().toISOString().slice(0, 10);
            const due = new Date(`${task.due_date}T00:00:00`).toLocaleDateString(undefined, {
                month: "short", day: "numeric", year: "numeric"
            });
            meta.append(makeElement("span", `due-date${overdue ? " is-overdue" : ""}`, `${overdue ? "Overdue · " : "Due · "}${due}`));
        }
        card.append(meta);
        return card;
    }

    function openEditor(card, task) {
        if (card.querySelector(".edit-form")) return;
        const form = makeElement("form", "edit-form water-glass");
        const title = makeElement("input");
        title.name = "title";
        title.maxLength = 200;
        title.required = true;
        title.value = task.title;
        title.setAttribute("aria-label", "Task title");
        const description = makeElement("textarea");
        description.name = "description";
        description.value = task.description || "";
        description.placeholder = "Add a few details (optional)";
        description.setAttribute("aria-label", "Description");
        const options = makeElement("div", "edit-options");
        const priority = makeElement("select");
        priority.name = "priority";
        priority.setAttribute("aria-label", "Priority");
        [["low", "Low priority"], ["medium", "Medium priority"], ["high", "High priority"]].forEach(([value, label]) => {
            const option = makeElement("option", "", label);
            option.value = value;
            option.selected = value === task.priority;
            priority.append(option);
        });
        const dueDate = makeElement("input");
        dueDate.type = "date";
        dueDate.name = "due_date";
        dueDate.value = task.due_date || "";
        dueDate.setAttribute("aria-label", "Due date");
        const save = makeElement("button", "save-button", "Save changes");
        save.type = "submit";
        const cancel = makeElement("button", "cancel-button", "Cancel");
        cancel.type = "button";
        cancel.addEventListener("click", () => form.remove());
        options.append(priority, dueDate, save, cancel);
        form.append(title, description, options);
        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            save.disabled = true;
            statusMessage.textContent = "";
            try {
                const updated = await request(`${apiUrl}${task.id}/`, {
                    method: "PATCH",
                    body: JSON.stringify({
                        title: title.value.trim(),
                        description: description.value,
                        priority: priority.value,
                        due_date: dueDate.value,
                        completed: task.completed
                    })
                });
                tasks = tasks.map((item) => item.id === task.id ? updated : item);
                render();
            } catch (error) {
                showError(error);
                save.disabled = false;
            }
        });
        card.append(form);
        title.focus();
    }

    function render() {
        taskList.replaceChildren();
        const visibleTasks = tasks.filter((task) => {
            if (activeFilter === "active") return !task.completed;
            if (activeFilter === "completed") return task.completed;
            return true;
        });
        visibleTasks.forEach((task, index) => taskList.append(renderTask(task, index)));
        document.querySelector("#total-count").textContent = tasks.length;
        document.querySelector("#completed-count").textContent = tasks.filter((task) => task.completed).length;
        document.querySelector("#open-count").textContent = tasks.filter((task) => !task.completed).length;
        document.querySelector("#visible-count").textContent = visibleTasks.length;
        emptyState.hidden = visibleTasks.length > 0;
        document.querySelector("#empty-title").textContent = tasks.length === 0 ? "Your next win starts here" : "Nothing to see here";
        document.querySelector("#empty-description").textContent = tasks.length === 0
            ? "Add a task above and turn your plans into progress."
            : "Try another filter or add a new task.";
    }

    document.querySelectorAll(".filter-button").forEach((button) => {
        button.addEventListener("click", () => {
            activeFilter = button.dataset.filter;
            document.querySelectorAll(".filter-button").forEach((item) => item.classList.toggle("is-active", item === button));
            render();
        });
    });

    createForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        statusMessage.textContent = "";
        const submitButton = createForm.querySelector('button[type="submit"]');
        submitButton.disabled = true;
        const values = new FormData(createForm);
        try {
            const task = await request(apiUrl, {
                method: "POST",
                body: JSON.stringify({
                    title: values.get("title").trim(),
                    description: values.get("description"),
                    priority: values.get("priority"),
                    due_date: values.get("due_date"),
                    completed: false
                })
            });
            tasks.unshift(task);
            activeFilter = "all";
            document.querySelectorAll(".filter-button").forEach((button) => button.classList.toggle("is-active", button.dataset.filter === "all"));
            createForm.reset();
            render();
        } catch (error) {
            showError(error);
        } finally {
            submitButton.disabled = false;
        }
    });

    createCategoryForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        categoryStatus.textContent = "";
        categoryStatus.className = "category-message";
        const submitButton = createCategoryForm.querySelector('button[type="submit"]');
        const name = new FormData(createCategoryForm).get("name").trim();
        submitButton.disabled = true;
        try {
            const category = await request("/categories/", {
                method: "POST",
                body: JSON.stringify({ name })
            });
            createCategoryForm.reset();
            categoryStatus.textContent = `${category.name} created.`;
            categoryStatus.classList.add("category-message-success");
        } catch (error) {
            categoryStatus.textContent = error.message || "Could not create the category.";
            categoryStatus.classList.add("category-message-error");
        } finally {
            submitButton.disabled = false;
        }
    });

    request(apiUrl)
        .then((loadedTasks) => {
            tasks = loadedTasks;
            render();
        })
        .catch(showError);
})();
