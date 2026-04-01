const header = document.querySelector('.site-header');
const toggle = document.querySelector('.nav-toggle');

if (toggle) {
  toggle.addEventListener('click', () => {
    header.classList.toggle('open');
  });
}

const tagContainer = document.querySelector('#condition-tags');
const detailsContainer = document.querySelector('#condition-details');

if (tagContainer && detailsContainer) {
  const renderDetails = () => {
    detailsContainer.innerHTML = '';
    const selected = tagContainer.querySelectorAll('input[type="checkbox"]:checked');

    selected.forEach((checkbox) => {
      const label = checkbox.dataset.label || checkbox.value;
      const safeId = `detail-${checkbox.value}`;
      const wrapper = document.createElement('div');
      wrapper.className = 'detail-field';
      wrapper.innerHTML = `
        <label for="${safeId}">Details for ${label}</label>
        <textarea id="${safeId}" name="${safeId}" placeholder="Add details (diagnosis, medication, diet restrictions, etc.)"></textarea>
      `;
      detailsContainer.appendChild(wrapper);
    });
  };

  tagContainer.addEventListener('change', renderDetails);
  renderDetails();
}

const continueButton = document.querySelector('#continue-btn');
if (continueButton) {
  continueButton.addEventListener('click', () => {
    window.location.href = 'diva.html';
  });
}

const calendarGrid = document.querySelector('#calendar-grid');
const monthLabel = document.querySelector('#calendar-month');
const yearLabel = document.querySelector('#calendar-year');
const prevButton = document.querySelector('#prev-month');
const nextButton = document.querySelector('#next-month');
const selectedLabel = document.querySelector('#calendar-selected');
const miniPrevTitle = document.querySelector('#mini-prev-title');
const miniNextTitle = document.querySelector('#mini-next-title');
const miniPrevGrid = document.querySelector('#mini-prev-grid');
const miniNextGrid = document.querySelector('#mini-next-grid');

if (calendarGrid && monthLabel && yearLabel && prevButton && nextButton) {
  const monthNames = [
    'January',
    'February',
    'March',
    'April',
    'May',
    'June',
    'July',
    'August',
    'September',
    'October',
    'November',
    'December',
  ];

  const startYear = 2026;
  const startMonth = 0;
  const endYear = 2030;
  const endMonth = 11;

  const monthIndex = (year, month) => year * 12 + month;
  const minIndex = monthIndex(startYear, startMonth);
  const maxIndex = monthIndex(endYear, endMonth);

  const today = new Date();
  let currentYear = today.getFullYear();
  let currentMonth = today.getMonth();

  if (monthIndex(currentYear, currentMonth) < minIndex) {
    currentYear = startYear;
    currentMonth = startMonth;
  }
  if (monthIndex(currentYear, currentMonth) > maxIndex) {
    currentYear = endYear;
    currentMonth = endMonth;
  }

  let selectedDate = null;

  const formatDateLabel = (year, month, day) =>
    `${day} ${monthNames[month]} ${year}`;

  const renderMini = (container, titleEl, year, month) => {
    if (!container || !titleEl) {
      return;
    }
    titleEl.textContent = `${monthNames[month]} ${year}`;
    container.innerHTML = '';
    const weekdayHead = ['S', 'M', 'T', 'W', 'T', 'F', 'S'];
    weekdayHead.forEach((day, index) => {
      const span = document.createElement('span');
      span.className = index === 0 ? 'mini-head mini-sun' : 'mini-head';
      span.textContent = day;
      container.appendChild(span);
    });

    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const totalCells = 42;
    let day = 1;
    for (let i = 0; i < totalCells; i += 1) {
      const span = document.createElement('span');
      if (i >= firstDay && day <= daysInMonth) {
        span.textContent = day;
        if (i % 7 === 0) {
          span.classList.add('mini-sun');
        }
        day += 1;
      } else {
        span.textContent = '';
      }
      container.appendChild(span);
    }
  };

  const renderCalendar = () => {
    monthLabel.textContent = monthNames[currentMonth];
    yearLabel.textContent = currentYear;

    calendarGrid.innerHTML = '';
    const firstDay = new Date(currentYear, currentMonth, 1).getDay();
    const daysInMonth = new Date(currentYear, currentMonth + 1, 0).getDate();
    const totalCells = 42;
    let day = 1;

    for (let i = 0; i < totalCells; i += 1) {
      const cell = document.createElement('div');
      cell.className = 'calendar-cell';
      if (i < firstDay || day > daysInMonth) {
        cell.classList.add('empty');
      } else {
        cell.classList.add('has-date');
        const dateSpan = document.createElement('span');
        dateSpan.className = 'calendar-date';
        dateSpan.textContent = day;
        if (i % 7 === 0) {
          dateSpan.classList.add('sunday');
        }
        if (
          currentYear === today.getFullYear() &&
          currentMonth === today.getMonth() &&
          day === today.getDate()
        ) {
          cell.classList.add('today');
        }
        const dateValue = `${currentYear}-${String(currentMonth + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
        cell.dataset.date = dateValue;
        cell.appendChild(dateSpan);
        day += 1;
      }
      if (selectedDate && cell.dataset.date === selectedDate) {
        cell.classList.add('selected');
      }
      calendarGrid.appendChild(cell);
    }

    const prevMonth = currentMonth - 1;
    const nextMonth = currentMonth + 1;
    const prevYear = prevMonth < 0 ? currentYear - 1 : currentYear;
    const nextYear = nextMonth > 11 ? currentYear + 1 : currentYear;
    renderMini(
      miniPrevGrid,
      miniPrevTitle,
      prevYear,
      (prevMonth + 12) % 12
    );
    renderMini(
      miniNextGrid,
      miniNextTitle,
      nextYear,
      nextMonth % 12
    );

    prevButton.disabled = monthIndex(currentYear, currentMonth) <= minIndex;
    nextButton.disabled = monthIndex(currentYear, currentMonth) >= maxIndex;
  };

  calendarGrid.addEventListener('click', (event) => {
    const target = event.target.closest('.calendar-cell.has-date');
    if (!target) {
      return;
    }
    selectedDate = target.dataset.date;
    const [year, month, day] = selectedDate.split('-').map(Number);
    if (selectedLabel) {
      selectedLabel.textContent = `Selected date: ${formatDateLabel(
        year,
        month - 1,
        day
      )}`;
    }
    renderCalendar();
  });

  prevButton.addEventListener('click', () => {
    if (monthIndex(currentYear, currentMonth) <= minIndex) {
      return;
    }
    currentMonth -= 1;
    if (currentMonth < 0) {
      currentMonth = 11;
      currentYear -= 1;
    }
    renderCalendar();
  });

  nextButton.addEventListener('click', () => {
    if (monthIndex(currentYear, currentMonth) >= maxIndex) {
      return;
    }
    currentMonth += 1;
    if (currentMonth > 11) {
      currentMonth = 0;
      currentYear += 1;
    }
    renderCalendar();
  });

  renderCalendar();
}
