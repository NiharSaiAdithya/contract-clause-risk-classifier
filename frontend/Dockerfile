FROM node:20-slim

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm install

COPY . .

EXPOSE 5173

# --host so the dev server binds all interfaces, not just the container's internal localhost --
# otherwise it's unreachable from outside the container even with the port mapped.
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
