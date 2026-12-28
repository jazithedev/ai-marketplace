<?php

declare(strict_types=1);

namespace App\Module\Order\Domain;

interface OrderRepository
{
    public function get(OrderId $id): Order;

    public function save(Order $order): void;
}
