from utils.logger import logger

class ParameterOptimizer:
    def __init__(self, parameter_space, population_size=50, generations=30, mutation_rate=0.2, 
                crossover_rate=0.7, objective='sharpe_ratio', elite_ratio=0.1, parallel_workers=1):
        """
        Khởi tạo trình tối ưu hóa di truyền
        
        Parameters:
        -----------
        parameter_space : dict
            Dictionary mô tả không gian tham số cần tối ưu, định dạng:
            {
                'param_name': {'min': min_value, 'max': max_value, 'type': 'int'/'float', 'step': step_value (for float)}
            }
        population_size : int, default=50
            Kích thước quần thể trong mỗi thế hệ
        generations : int, default=30
            Số thế hệ tối đa
        mutation_rate : float, default=0.2
            Tỷ lệ đột biến (0-1)
        crossover_rate : float, default=0.7
            Tỷ lệ lai ghép (0-1)
        objective : str, default='sharpe_ratio'
            Mục tiêu tối ưu ('sharpe_ratio', 'sortino_ratio', 'profit', 'win_rate')
        elite_ratio : float, default=0.1
            Tỷ lệ cá thể ưu tú được giữ lại nguyên vẹn (0-1)
        parallel_workers : int, default=1
            Số luồng xử lý song song cho việc tính toán fitness
        """
        self.parameter_space = parameter_space
        self.population_size = population_size
        self.generations = generations
        self.mutation_rate = mutation_rate
        self.crossover_rate = crossover_rate
        self.objective = objective
        self.elite_ratio = elite_ratio
        self.parallel_workers = parallel_workers
        self.cancel_flag = False  # Cờ để dừng quá trình tối ưu hóa giữa chừng
        self.generation_stats = []  # Lưu thống kê về mỗi thế hệ
        logger.info(f"Khởi tạo ParameterOptimizer với quần thể {population_size}, {generations} thế hệ, sử dụng {parallel_workers} luồng")
    
    def _evaluate_population(self, population):
        """Đánh giá độ thích nghi của toàn bộ quần thể"""
        fitness_values = []
        
        if self.parallel_workers > 1:
            try:
                # Sử dụng ThreadPoolExecutor để xử lý song song
                from concurrent.futures import ThreadPoolExecutor
                import numpy as np
                
                # Chia quần thể thành các batch để xử lý song song
                batch_size = max(1, len(population) // (self.parallel_workers * 2))
                batches = [population[i:i+batch_size] for i in range(0, len(population), batch_size)]
                
                logger.info(f"Đánh giá quần thể sử dụng {self.parallel_workers} luồng, {len(batches)} batches")
                
                # Sử dụng ThreadPoolExecutor thay vì ProcessPoolExecutor để tránh vấn đề pickle
                with ThreadPoolExecutor(max_workers=self.parallel_workers) as executor:
                    # Map hàm đánh giá batch đến tất cả các batch
                    results = list(executor.map(self._evaluate_batch, batches))
                
                # Ghép các kết quả lại
                for result_batch in results:
                    fitness_values.extend(result_batch)
                
                # Cần đảm bảo số lượng kết quả bằng số lượng cá thể
                if len(fitness_values) != len(population):
                    logger.error(f"Lỗi: Số lượng fitness values ({len(fitness_values)}) khác số lượng cá thể ({len(population)})")
                    # Thêm giá trị giả nếu thiếu
                    while len(fitness_values) < len(population):
                        fitness_values.append(float('-inf'))
                    # Cắt bớt nếu thừa
                    if len(fitness_values) > len(population):
                        fitness_values = fitness_values[:len(population)]
                
            except Exception as e:
                logger.error(f"Lỗi khi đánh giá song song: {str(e)}")
                logger.warning("Chuyển sang đánh giá tuần tự")
                # Nếu đánh giá song song thất bại, chuyển sang đánh giá tuần tự
                fitness_values = []
                for i, individual in enumerate(population):
                    try:
                        fitness = self.fitness_function(individual)
                        fitness_values.append(fitness)
                    except Exception as e:
                        logger.error(f"Lỗi khi đánh giá cá thể {individual}: {str(e)}")
                        fitness_values.append(float('-inf'))
        else:
            # Đánh giá tuần tự
            for i, individual in enumerate(population):
                try:
                    fitness = self.fitness_function(individual)
                    fitness_values.append(fitness)
                    
                    # Log tiến độ
                    if (i+1) % 10 == 0 or (i+1) == len(population):
                        progress = (i+1) / len(population) * 100
                        logger.debug(f"Đã đánh giá {i+1}/{len(population)} cá thể ({progress:.1f}%)")
                except Exception as e:
                    logger.error(f"Lỗi khi đánh giá cá thể {individual}: {str(e)}")
                    # Gán điểm số rất thấp cho cá thể lỗi
                    fitness_values.append(float('-inf'))
        
        # Kết hợp cá thể và điểm số
        evaluated_population = list(zip(population, fitness_values))
        
        # Sắp xếp theo độ thích nghi giảm dần
        evaluated_population.sort(key=lambda x: x[1], reverse=True)
        
        return evaluated_population

    def _evaluate_batch(self, batch):
        """Đánh giá một batch các cá thể, hàm hỗ trợ cho xử lý song song"""
        results = []
        for individual in batch:
            try:
                fitness = self.fitness_function(individual)
                results.append(fitness)
            except Exception as e:
                # Xử lý lỗi để một cá thể gặp lỗi không làm crash toàn bộ quá trình
                logger.error(f"Lỗi khi đánh giá cá thể {individual}: {e}")
                results.append(float('-inf'))  # Gán điểm số rất thấp cho cá thể lỗi
        return results
        
    def _initialize_population(self):
        """Khởi tạo quần thể ngẫu nhiên dựa trên không gian tham số"""
        import numpy as np
        import random
        
        population = []
        for _ in range(self.population_size):
            individual = {}
            for param_name, param_config in self.parameter_space.items():
                if param_config['type'] == 'int':
                    value = random.randint(param_config['min'], param_config['max'])
                else:  # float
                    step = param_config.get('step', 0.01)
                    value = param_config['min'] + step * random.randint(0, int((param_config['max'] - param_config['min']) / step))
                individual[param_name] = value
            population.append(individual)
        return population
        
    def _selection(self, evaluated_population):
        """Chọn lọc các cá thể sẽ tham gia vào việc tạo thế hệ mới"""
        import random
        
        # Số lượng elite giữ lại
        elite_count = max(1, int(self.population_size * self.elite_ratio))
        
        # Lấy các cá thể elite
        elites = evaluated_population[:elite_count]
        
        # Chuẩn bị tournament selection cho phần còn lại
        tournament_size = 3
        selected = []
        
        # Số cá thể cần chọn thêm
        remaining_spots = self.population_size - elite_count
        
        for _ in range(remaining_spots):
            # Chọn ngẫu nhiên tournament_size cá thể
            tournament = random.sample(evaluated_population, tournament_size)
            # Lấy cá thể có điểm fitness cao nhất
            winner = max(tournament, key=lambda x: x[1])
            selected.append(winner[0])
        
        # Trả về elite và các cá thể được chọn
        return [e[0] for e in elites], selected
        
    def _crossover(self, parent1, parent2):
        """Lai ghép hai cá thể để tạo ra hai cá thể con"""
        import random
        
        if random.random() > self.crossover_rate:
            return parent1.copy(), parent2.copy()
        
        child1, child2 = {}, {}
        
        # Chọn điểm cắt
        crossover_point = random.randint(1, len(self.parameter_space) - 1)
        
        # Lấy danh sách tham số
        params = list(self.parameter_space.keys())
        
        # Tạo cá thể con thứ nhất
        for i, param in enumerate(params):
            if i < crossover_point:
                child1[param] = parent1[param]
                child2[param] = parent2[param]
            else:
                child1[param] = parent2[param]
                child2[param] = parent1[param]
        
        return child1, child2
        
    def _mutation(self, individual):
        """Đột biến một cá thể"""
        import random
        
        mutated = individual.copy()
        
        for param, config in self.parameter_space.items():
            # Đột biến với xác suất mutation_rate
            if random.random() < self.mutation_rate:
                if config['type'] == 'int':
                    mutated[param] = random.randint(config['min'], config['max'])
                else:  # float
                    step = config.get('step', 0.01)
                    mutated[param] = config['min'] + step * random.randint(0, int((config['max'] - config['min']) / step))
        
        return mutated
        
    def cancel_optimization(self):
        """Đặt cờ hủy để dừng quá trình tối ưu hóa"""
        self.cancel_flag = True
        logger.info("Đã gửi tín hiệu hủy quá trình tối ưu hóa")
    
    def run(self, fitness_function):
        """
        Chạy thuật toán di truyền để tìm bộ tham số tối ưu
        
        Parameters:
        -----------
        fitness_function : function
            Hàm đánh giá độ thích nghi cho mỗi bộ tham số
            
        Returns:
        --------
        tuple
            (best_params, best_fitness) - Bộ tham số tối ưu và giá trị fitness tương ứng
        """
        import random
        import time
        
        # Reset cờ hủy và thống kê
        self.cancel_flag = False
        self.generation_stats = []
        
        # Lưu lại hàm fitness
        self.fitness_function = fitness_function
        
        # Khởi tạo quần thể
        population = self._initialize_population()
        
        # Biến theo dõi
        best_individual = None
        best_fitness = float('-inf')
        no_improvement_count = 0
        max_no_improvement = 5  # Dừng sau 5 thế hệ không có cải tiến
        
        start_time = time.time()
        
        # Vòng lặp chính
        for generation in range(self.generations):
            # Kiểm tra cờ hủy - nếu đã được đặt thì dừng quá trình tối ưu
            if self.cancel_flag:
                logger.info(f"Quá trình tối ưu bị hủy sau {generation} thế hệ")
                # Lưu lại thống kê về thế hệ vừa xử lý
                self.generation_stats.append({
                    'generation': generation,
                    'best_fitness': best_fitness if best_individual else float('-inf'),
                    'was_cancelled': True,
                    'avg_fitness': 0
                })
                break
                
            # Đánh giá quần thể
            evaluated_population = self._evaluate_population(population)
            
            # Tìm cá thể tốt nhất trong thế hệ này
            current_best = evaluated_population[0]
            current_best_fitness = current_best[1]
            
            # Lưu thống kê về thế hệ
            avg_fitness = sum(ind[1] for ind in evaluated_population) / len(evaluated_population)
            self.generation_stats.append({
                'generation': generation,
                'best_fitness': current_best_fitness,
                'avg_fitness': avg_fitness,
                'best_params': current_best[0].copy()
            })
            
            # Kiểm tra xem có cải tiến so với thế hệ trước không
            improved = False
            if current_best_fitness > best_fitness:
                best_individual = current_best[0].copy()
                best_fitness = current_best_fitness
                improved = True
                no_improvement_count = 0
                logger.info(f"Thế hệ {generation+1}/{self.generations}: Tìm thấy bộ tham số tốt hơn, điểm số = {best_fitness:.4f}")
            else:
                no_improvement_count += 1
            
            # Log thông tin về thế hệ
            logger.debug(f"Thế hệ {generation+1}/{self.generations} - "
                        f"Tốt nhất: {current_best_fitness:.4f}, Trung bình: {avg_fitness:.4f}")
            
            # Dừng sớm nếu không có cải tiến sau nhiều thế hệ
            if no_improvement_count >= max_no_improvement:
                logger.info(f"Dừng sớm sau {generation+1} thế hệ do không có cải tiến")
                break
            
            # Lựa chọn
            elites, selected = self._selection(evaluated_population)
            
            # Tạo thế hệ mới
            next_generation = elites.copy()  # Giữ lại elite
            
            # Số cá thể cần tạo thêm
            remaining = self.population_size - len(next_generation)
            
            # Lai ghép và đột biến để tạo cá thể mới
            while len(next_generation) < self.population_size:
                # Chọn hai cá thể cha mẹ
                parent1 = random.choice(selected)
                parent2 = random.choice(selected)
                
                # Lai ghép
                child1, child2 = self._crossover(parent1, parent2)
                
                # Đột biến
                child1 = self._mutation(child1)
                child2 = self._mutation(child2)
                
                # Thêm vào thế hệ mới
                next_generation.append(child1)
                if len(next_generation) < self.population_size:
                    next_generation.append(child2)
            
            # Cập nhật quần thể
            population = next_generation
        
        # Đánh giá lần cuối để đảm bảo không bỏ sót cá thể tốt
        if not self.cancel_flag:
            final_evaluated = self._evaluate_population(population)
            final_best = final_evaluated[0]
            if final_best[1] > best_fitness:
                best_individual = final_best[0].copy()
                best_fitness = final_best[1]
        
        # Thống kê thời gian thực thi
        execution_time = time.time() - start_time
        
        if self.cancel_flag:
            logger.info(f"Quá trình tối ưu bị hủy sau {execution_time:.2f} giây")
            if best_individual:
                logger.info(f"Bộ tham số tốt nhất đến thời điểm hủy: {best_individual}, điểm số: {best_fitness:.4f}")
        else:
            logger.info(f"Quá trình tối ưu hoàn tất sau {execution_time:.2f} giây")
            logger.info(f"Bộ tham số tối ưu: {best_individual}, điểm số: {best_fitness:.4f}")
        
        # Đảm bảo luôn trả về tham số tốt nhất, ngay cả khi bị hủy
        if best_individual:
            return best_individual, best_fitness
        else:
            # Nếu chưa đánh giá được cá thể nào (hiếm gặp), trả về tham số mặc định
            default_params = {}
            for param, config in self.parameter_space.items():
                if config['type'] == 'int':
                    default_params[param] = (config['min'] + config['max']) // 2
                else:
                    default_params[param] = (config['min'] + config['max']) / 2
            return default_params, float('-inf')
    
    def plot_convergence(self, save_path=None, show=False):
        """
        Vẽ đồ thị hội tụ của quá trình tối ưu hóa
        
        Parameters:
        -----------
        save_path : str, optional
            Đường dẫn để lưu biểu đồ
        show : bool, default=False
            Hiển thị biểu đồ
        """
        try:
            import matplotlib.pyplot as plt
            import numpy as np
            
            if not self.generation_stats:
                logger.warning("Không có dữ liệu về quá trình hội tụ để vẽ biểu đồ")
                return
                
            generations = [stat['generation'] for stat in self.generation_stats]
            best_fitness = [stat['best_fitness'] for stat in self.generation_stats]
            avg_fitness = [stat['avg_fitness'] for stat in self.generation_stats]
            
            plt.figure(figsize=(10, 6))
            plt.plot(generations, best_fitness, 'b-', label='Tốt nhất')
            plt.plot(generations, avg_fitness, 'r-', label='Trung bình')
            
            plt.title(f'Hội tụ của thuật toán di truyền - {self.objective}')
            plt.xlabel('Thế hệ')
            plt.ylabel('Độ thích nghi')
            plt.grid(True)
            plt.legend()
            
            # Vẽ điểm đánh dấu điểm dừng nếu bị hủy
            was_cancelled = any(stat.get('was_cancelled', False) for stat in self.generation_stats)
            if was_cancelled:
                cancel_gen = next((i for i, stat in enumerate(self.generation_stats) if stat.get('was_cancelled', False)), None)
                if cancel_gen is not None:
                    plt.scatter([generations[cancel_gen]], [best_fitness[cancel_gen]], color='red', s=100, zorder=5)
                    plt.annotate('Cancelled', 
                                xy=(generations[cancel_gen], best_fitness[cancel_gen]),
                                xytext=(generations[cancel_gen]+0.5, best_fitness[cancel_gen]*1.05),
                                arrowprops=dict(facecolor='red', shrink=0.05))
            
            if save_path:
                plt.savefig(save_path, dpi=100, bbox_inches='tight')
            
            if show:
                plt.show()
            
            plt.close()
            
        except Exception as e:
            logger.error(f"Lỗi khi vẽ biểu đồ hội tụ: {e}")