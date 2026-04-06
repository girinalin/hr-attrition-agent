import type { Message } from '../App';

type Employee = {
  id: string;
  name: string;
  role: string;
  location: string;
};

type Props = {
  employees: Employee[];
  selectedId: string;
  onSelect: (employee: Employee) => void;
};

function EmployeeSidebar({ employees, selectedId, onSelect }: Props) {
  return (
    <div>
      <p>Pick an employee to review with the strategist.</p>
      <ul className="employee-list">
        {employees.map((employee) => (
          <li
            key={employee.id}
            className={`employee-item ${employee.id === selectedId ? 'selected' : ''}`}
            onClick={() => onSelect(employee)}
          >
            <strong>{employee.name}</strong>
            <div>{employee.role}</div>
            <small>{employee.location}</small>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default EmployeeSidebar;
