<?php

declare(strict_types=1);

namespace App\Tests\Unit\Module\Billing;

use App\Module\Billing\Application\IssueInvoiceHandler;
use App\Module\Billing\Infrastructure\Listener\IssueInvoiceWhenOrderPlaced;
use App\Module\Order\Contract\OrderPlacedNotice;
use App\Module\Shared\Domain\Money;
use App\Tests\Fake\InMemoryInvoiceRepository;
use PHPUnit\Framework\TestCase;

final class IssueInvoiceWhenOrderPlacedTest extends TestCase
{
    public function testAPlacedOrderGetsAnInvoice(): void
    {
        // Arrange
        $invoices = new InMemoryInvoiceRepository();
        $listener = new IssueInvoiceWhenOrderPlaced(new IssueInvoiceHandler($invoices));

        // Act
        $listener(new OrderPlacedNotice(orderId: 'order-1', total: new Money(cents: 1500, currency: 'EUR')));

        // Assert
        self::assertTrue($invoices->existsForOrder('order-1'));
    }
}
