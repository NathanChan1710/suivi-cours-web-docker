export function chartData(courses) {
  return courses.filter(course => course.total_minutes > 0)
    .map(course => ({ name: course.title, y: course.total_minutes }));
}

